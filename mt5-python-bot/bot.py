import argparse
import json
import logging
import time
from datetime import datetime
from pathlib import Path

import MetaTrader5 as mt5
import pandas as pd

from config import Config, TIMEFRAMES
from risk import calculate_volume, daily_loss_exceeded
from strategy import add_indicators, get_signal

BASE = Path(__file__).resolve().parent
LOG_DIR = BASE / "logs"
STATE_FILE = BASE / "runtime_state.json"

def setup_logging():
    LOG_DIR.mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.StreamHandler(), logging.FileHandler(LOG_DIR / "mt5_bot.log", encoding="utf-8")],
    )

def connect(cfg: Config):
    kwargs = {}
    if cfg.mt5_path:
        kwargs["path"] = cfg.mt5_path
    if not mt5.initialize(**kwargs):
        raise RuntimeError(f"MT5 initialize failed: {mt5.last_error()}")
    if cfg.login and cfg.password and cfg.server:
        if not mt5.login(cfg.login, password=cfg.password, server=cfg.server):
            raise RuntimeError(f"MT5 login failed: {mt5.last_error()}")
    account = mt5.account_info()
    if account is None:
        raise RuntimeError(f"Cannot read MT5 account: {mt5.last_error()}")
    if account.trade_mode == 2 and not cfg.allow_live_trading:
        raise RuntimeError("REAL account detected. Live trading is blocked unless ALLOW_LIVE_TRADING=true.")
    if account.trade_mode != 0:
        logging.warning("Account is not a demo account (trade_mode=%s).", account.trade_mode)
    logging.info("Connected: login=%s server=%s equity=%.2f currency=%s",
                 account.login, account.server, account.equity, account.currency)
    return account

def get_rates(cfg: Config):
    tf_name = TIMEFRAMES.get(cfg.timeframe_name)
    if not tf_name:
        raise ValueError(f"Unsupported timeframe {cfg.timeframe_name}")
    timeframe = getattr(mt5, tf_name)
    rates = mt5.copy_rates_from_pos(cfg.symbol, timeframe, 1, cfg.bars)
    if rates is None or len(rates) < max(cfg.slow_ema, cfg.atr_period) + 5:
        raise RuntimeError(f"Not enough rates for {cfg.symbol}: {mt5.last_error()}")
    return pd.DataFrame(rates)

def current_spread_points(symbol_info):
    tick = mt5.symbol_info_tick(symbol_info.name)
    if tick is None or symbol_info.point <= 0:
        return None, None
    return (tick.ask - tick.bid) / symbol_info.point, tick

def existing_position(symbol: str, magic: int):
    positions = mt5.positions_get(symbol=symbol)
    if positions is None:
        return None
    for position in positions:
        if position.magic == magic:
            return position
    return None

def state_day_start(equity: float) -> float:
    today = datetime.now().astimezone().date().isoformat()
    try:
        state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except Exception:
        state = {}
    if state.get("date") != today:
        state = {"date": today, "start_equity": equity}
        STATE_FILE.write_text(json.dumps(state, indent=2), encoding="utf-8")
    return float(state["start_equity"])

def send_market_order(cfg: Config, signal: str, atr: float, info, tick, account):
    point = float(info.point)
    digits = int(info.digits)
    stop_distance = max(atr * cfg.atr_sl_multiplier, float(info.trade_stops_level or 0) * point + 2 * point)
    volume = calculate_volume(mt5, info, float(account.equity), cfg.risk_per_trade_pct, stop_distance)
    if volume <= 0:
        logging.warning("Calculated volume below broker minimum or tick-value data unavailable; no order sent.")
        return
    is_buy = signal == "BUY"
    entry = float(tick.ask if is_buy else tick.bid)
    sl = entry - stop_distance if is_buy else entry + stop_distance
    tp_distance = stop_distance * cfg.reward_risk
    tp = entry + tp_distance if is_buy else entry - tp_distance
    request = {
        "action": mt5.TRADE_ACTION_DEAL, "symbol": cfg.symbol, "volume": volume,
        "type": mt5.ORDER_TYPE_BUY if is_buy else mt5.ORDER_TYPE_SELL,
        "price": round(entry, digits), "sl": round(sl, digits), "tp": round(tp, digits),
        "deviation": cfg.deviation_points, "magic": cfg.magic,
        "comment": "Python EMA-ATR bot", "type_time": mt5.ORDER_TIME_GTC,
        "type_filling": mt5.ORDER_FILLING_IOC,
    }
    check = mt5.order_check(request)
    if check is None:
        logging.error("Order check failed: %s", mt5.last_error())
        return
    logging.info("Order preview %s", request)
    if not cfg.enable_trading:
        logging.info("ENABLE_TRADING=false: preview only; no order sent.")
        return
    result = mt5.order_send(request)
    if result is None:
        logging.error("order_send returned None: %s", mt5.last_error())
        return
    logging.info("Order result retcode=%s comment=%s order=%s deal=%s",
                 result.retcode, result.comment, result.order, result.deal)
    if result.retcode != mt5.TRADE_RETCODE_DONE:
        logging.error("Broker did not confirm order as completed.")

def cycle(cfg: Config):
    account = mt5.account_info()
    if account is None:
        raise RuntimeError(f"account_info failed: {mt5.last_error()}")
    day_start = state_day_start(float(account.equity))
    if daily_loss_exceeded(float(account.equity), day_start, cfg.max_daily_loss_pct):
        logging.error("Daily equity loss limit reached. New trades blocked.")
        return
    if not mt5.symbol_select(cfg.symbol, True):
        raise RuntimeError(f"Could not select symbol {cfg.symbol}: {mt5.last_error()}")
    info = mt5.symbol_info(cfg.symbol)
    if info is None:
        raise RuntimeError(f"Unknown symbol {cfg.symbol}")
    spread, tick = current_spread_points(info)
    if spread is None or tick is None:
        logging.warning("No current tick available.")
        return
    if spread > cfg.max_spread_points:
        logging.info("Spread %.1f points exceeds maximum %d; skip.", spread, cfg.max_spread_points)
        return
    if existing_position(cfg.symbol, cfg.magic):
        logging.info("Existing position for this bot; skip new entry.")
        return
    df = add_indicators(get_rates(cfg), cfg.fast_ema, cfg.slow_ema, cfg.atr_period)
    signal = get_signal(df)
    logging.info("%s %s signal=%s close=%.5f ATR=%.5f spread=%.1f",
                 cfg.symbol, cfg.timeframe_name, signal, df.iloc[-1]["close"], df.iloc[-1]["atr"], spread)
    if signal in {"BUY", "SELL"}:
        send_market_order(cfg, signal, float(df.iloc[-1]["atr"]), info, tick, account)

def main():
    parser = argparse.ArgumentParser(description="MT5 EMA/ATR demo-first bot")
    parser.add_argument("--once", action="store_true", help="Run one analysis cycle then exit")
    args = parser.parse_args()
    setup_logging()
    cfg = Config()
    cfg.validate()
    connect(cfg)
    try:
        cycle(cfg)
        if not args.once:
            while True:
                time.sleep(max(2, cfg.poll_seconds))
                cycle(cfg)
    except KeyboardInterrupt:
        logging.info("Stopped by user.")
    finally:
        mt5.shutdown()
        logging.info("MT5 connection closed.")

if __name__ == "__main__":
    main()
