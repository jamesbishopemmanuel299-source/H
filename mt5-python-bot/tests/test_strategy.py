import pandas as pd
from strategy import add_indicators, get_signal

def test_indicators_are_added():
    data = pd.DataFrame({
        "close": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
        "high":  [2, 3, 4, 5, 6, 7, 8, 9, 10, 11],
        "low":   [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
    })
    result = add_indicators(data, 2, 4, 3)
    assert {"ema_fast", "ema_slow", "atr"}.issubset(result.columns)

def test_signal_returns_hold_when_too_few_rows():
    frame = pd.DataFrame({"ema_fast": [1], "ema_slow": [2], "atr": [1]})
    assert get_signal(frame) == "HOLD"
