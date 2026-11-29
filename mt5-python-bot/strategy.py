import pandas as pd

def add_indicators(frame: pd.DataFrame, fast: int, slow: int, atr_period: int) -> pd.DataFrame:
    df = frame.copy()
    df["ema_fast"] = df["close"].ewm(span=fast, adjust=False).mean()
    df["ema_slow"] = df["close"].ewm(span=slow, adjust=False).mean()
    previous_close = df["close"].shift(1)
    tr = pd.concat([
        df["high"] - df["low"],
        (df["high"] - previous_close).abs(),
        (df["low"] - previous_close).abs(),
    ], axis=1).max(axis=1)
    df["atr"] = tr.rolling(atr_period).mean()
    return df

def get_signal(df: pd.DataFrame) -> str:
    """Use only completed candles. DataFrame should exclude the currently forming bar."""
    if len(df) < 3:
        return "HOLD"
    prev, last = df.iloc[-2], df.iloc[-1]
    if pd.isna(last["atr"]) or last["atr"] <= 0:
        return "HOLD"
    if prev["ema_fast"] <= prev["ema_slow"] and last["ema_fast"] > last["ema_slow"]:
        return "BUY"
    if prev["ema_fast"] >= prev["ema_slow"] and last["ema_fast"] < last["ema_slow"]:
        return "SELL"
    return "HOLD"
