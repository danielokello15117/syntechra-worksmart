"""Observed time calculations; no fabricated or prefilled results."""
import math

def calculate_timing(manual: float, assisted: float) -> dict:
    if not all(math.isfinite(value) and value >= 0 for value in (manual, assisted)):
        raise ValueError("Durations must be finite and nonnegative.")
    delta = manual - assisted
    return {"manual_minutes": manual, "assisted_minutes": assisted, "difference_minutes": delta, "reduction_pct": delta / manual * 100 if manual else None}
