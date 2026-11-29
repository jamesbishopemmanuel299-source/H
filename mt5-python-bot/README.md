# MT5 Complete Trading Bot (Python)

A source-available MetaTrader 5 trading bot using Python and the MT5 terminal API.

**Safety defaults:** demo-first, automatic orders disabled, 0.5% risk per trade, 2% daily equity-loss stop, spread filter, ATR stop-loss/take-profit, and closed-candle EMA crossover signals.

This is an educational starter project, not a profitable-strategy guarantee. Backtest and forward-test on a demo account before considering live use.

## Requirements
- Windows 10/11 or Windows Server (the official MetaTrader5 Python package communicates with a running Windows MT5 terminal).
- Broker's MetaTrader 5 desktop terminal and a demo account.
- Python 3.10–3.12, 64-bit recommended.

This Python bridge does not run directly on ordinary Android. You can monitor/control the Windows computer remotely from Android.

## Install
1. Install MT5 from your broker and sign in to a **demo** account.
2. Open MT5, enable Algo Trading, and keep the terminal running.
3. Install Python from https://www.python.org/downloads/ (enable Add Python to PATH).
4. Open PowerShell in this folder and run:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env`. Set `MT5_LOGIN`, `MT5_PASSWORD`, and `MT5_SERVER` only if the script should log in itself. Otherwise sign in through the MT5 terminal. Never commit your real `.env` file or share broker credentials.

## Run safely
Keep these values initially:

```ini
ALLOW_LIVE_TRADING=false
ENABLE_TRADING=false
```

Run one connection/signal preview:

```powershell
python bot.py --once
```

Run continuously in preview-only mode:

```powershell
python bot.py
```

After thorough demo testing, set `ENABLE_TRADING=true` to permit demo orders. A real account is refused unless `ALLOW_LIVE_TRADING=true` is also set. Do not enable live trading just to test.

## Strategy
- M15 timeframe by default.
- BUY/SELL when fast EMA crosses slow EMA on the last two completed candles.
- ATR-based stop distance; take-profit is stop distance multiplied by reward/risk.
- Position sizing estimates volume from equity risk percentage and symbol tick-value/tick-size.
- One open position per symbol and magic number.
- Maximum spread and daily equity-loss filters.

The daily loss limit blocks new trades; it does not liquidate existing positions. Broker execution, slippage, stop-distance rules, and tick-value differences can affect results.

## Logs and stop
Logs: `logs/mt5_bot.log`. Daily baseline equity: `runtime_state.json`. Stop with Ctrl+C; open positions are not forcibly closed.

## Troubleshooting
- `initialize() failed`: open MT5, sign in, and check terminal path/credentials.
- `No prices`: check Market Watch and broker-specific symbol suffixes (e.g. EURUSD.a).
- `Invalid stops`: check broker minimum stop distance.
- `Invalid volume`: check symbol contract settings and broker volume minimum/step.
- `AutoTrading disabled`: enable Algo Trading and allow algorithmic trading in MT5 settings.

## Disclaimer
Provided as-is for learning and testing. It is not financial advice, does not guarantee profits, and can lose money. Use a demo account first. You are responsible for broker permissions, local laws, credential security, and all trades sent from your account.
