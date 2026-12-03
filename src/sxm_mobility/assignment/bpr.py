from __future__ import annotations

import math
from numbers import Real


def finite_value(value: object, label: str, *, positive: bool = False) -> float:
    domain = "positive" if positive else "nonnegative"
    if not isinstance(value, Real) or isinstance(value, bool):
        raise ValueError(f"{label} must be finite and {domain}, got {value!r}")
    try:
        number = float(value)
    except OverflowError as error:
        raise ValueError(f"{label} exceeds the supported numeric range") from error
    if not math.isfinite(number) or number < 0 or (positive and number == 0):
        raise ValueError(f"{label} must be finite and {domain}, got {value!r}")
    return number


def travel_time(t0: float, flow: float, capacity: float, alpha: float, beta: float) -> float:
    """Evaluate BPR for validated inputs and reject an unrepresentable cost."""
    try:
        time = t0 * (1.0 + alpha * ((flow / capacity) ** beta)) if alpha else t0
    except OverflowError as error:
        raise ValueError(
            "BPR travel time overflows; check demand, capacity and parameters"
        ) from error
    if not math.isfinite(time):
        raise ValueError("BPR travel time is nonfinite; check demand, capacity and parameters")
    return time


def bpr_time(
    t0: float, flow: float, capacity: float, alpha: float = 0.15, beta: float = 4.0
) -> float:
    """Return BPR travel time in seconds for an active directed link."""
    return travel_time(
        finite_value(t0, "free-flow time", positive=True),
        finite_value(flow, "flow"),
        finite_value(capacity, "capacity", positive=True),
        finite_value(alpha, "alpha"),
        finite_value(beta, "beta", positive=True),
    )
