from dataclasses import dataclass
from dotenv import load_dotenv
import os

load_dotenv()

def _bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}

def _int(name: str, default: int) -> int:
    return int(os.getenv(name, str(default)))

def _float(name: str, default: float) -> float:
    return float(os.getenv(name, str(default)))

@dataclass(frozen=True)
class Config:
    mt5_path: str = os.getenv("MT5_PATH", "").strip()
    login: int = _int("MT5_LOGIN", 0)
    password: str = os.getenv("MT5_PASSWORD", "")
    server: str = os.getenv("MT5_SERVER", "")
    enable_trading: bool = _bool("ENABLE_TRADING", False)
    allow_live_trading: bool = _bool("ALLOW_LIVE_TRADING", False)
    symbol: str = os.getenv("SYMBOL", "EURUSD").strip()
    timeframe_name: str = os.getenv("TIMEFRAME", "M15").upper()
    poll_seconds: int = _int("POLL_SECONDS", 10)
    bars: int = _int("BARS", 250)
    magic: int = _int("MAGIC", 26061129)
    deviation_points: int = _int("DEVIATION_POINTS", 20)
    max_spread_points: int = _int("MAX_SPREAD_POINTS", 30)
    risk_per_trade_pct: float = _float("RISK_PER_TRADE_PCT", 0.5)
    max_daily_loss_pct: float = _float("MAX_DAILY_LOSS_PCT", 2.0)
    atr_period: int = _int("ATR_PERIOD", 14)
    atr_sl_multiplier: float = _float("ATR_SL_MULTIPLIER", 2.0)
    reward_risk: float = _float("REWARD_RISK", 2.0)
    fast_ema: int = _int("FAST_EMA", 9)
    slow_ema: int = _int("SLOW_EMA", 21)

    def validate(self):
        if not self.symbol:
            raise ValueError("SYMBOL cannot be blank")
        if self.fast_ema < 2 or self.slow_ema <= self.fast_ema:
            raise ValueError("Require SLOW_EMA > FAST_EMA >= 2")
        if self.atr_period < 2 or self.bars < max(self.slow_ema, self.atr_period) + 10:
            raise ValueError("Increase BARS and ATR_PERIOD")
        if not 0 < self.risk_per_trade_pct <= 2:
            raise ValueError("RISK_PER_TRADE_PCT must be > 0 and <= 2")
        if not 0 < self.max_daily_loss_pct <= 10:
            raise ValueError("MAX_DAILY_LOSS_PCT must be > 0 and <= 10")
        if self.atr_sl_multiplier <= 0 or self.reward_risk <= 0:
            raise ValueError("ATR_SL_MULTIPLIER and REWARD_RISK must be positive")

TIMEFRAMES = {
    "M1": "TIMEFRAME_M1", "M5": "TIMEFRAME_M5", "M15": "TIMEFRAME_M15",
    "M30": "TIMEFRAME_M30", "H1": "TIMEFRAME_H1", "H4": "TIMEFRAME_H4",
    "D1": "TIMEFRAME_D1",
}
