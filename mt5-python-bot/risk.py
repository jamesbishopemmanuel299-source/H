import math

def calculate_volume(mt5, symbol_info, equity: float, risk_pct: float, stop_distance: float) -> float:
    """Estimate lots from tick value and tick size, then round down to broker volume step."""
    if stop_distance <= 0 or equity <= 0:
        return 0.0
    tick_size = float(symbol_info.trade_tick_size or 0)
    tick_value = float(symbol_info.trade_tick_value_loss or symbol_info.trade_tick_value or 0)
    if tick_size <= 0 or tick_value <= 0:
        return 0.0
    risk_cash = equity * risk_pct / 100.0
    loss_per_lot = (stop_distance / tick_size) * tick_value
    if loss_per_lot <= 0:
        return 0.0
    raw = risk_cash / loss_per_lot
    step = float(symbol_info.volume_step or 0.01)
    minimum = float(symbol_info.volume_min or step)
    maximum = float(symbol_info.volume_max or raw)
    volume = math.floor(raw / step) * step
    volume = min(volume, maximum)
    if volume < minimum:
        return 0.0
    digits = max(0, min(8, int(round(-math.log10(step))) if step < 1 else 0))
    return round(volume, digits)

def daily_loss_exceeded(equity: float, day_start_equity: float, max_loss_pct: float) -> bool:
    if day_start_equity <= 0:
        return True
    loss_pct = (day_start_equity - equity) / day_start_equity * 100.0
    return loss_pct >= max_loss_pct
