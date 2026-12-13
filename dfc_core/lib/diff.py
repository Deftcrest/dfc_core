"""Compare current and incoming values; flag large price moves."""
import math
from decimal import Decimal

PRICE_TOL = 1e-6


def same(a, b) -> bool:
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(float(a), float(b), rel_tol=0, abs_tol=PRICE_TOL)
    return (None if a is False or a == "" else a) == (None if b is False or b == "" else b)


def compute_changes(current: dict, incoming: dict) -> dict:
    """Return {field: [old, new]} for fields present in `incoming` that differ."""
    return {f: [current.get(f), v] for f, v in incoming.items() if not same(current.get(f), v)}


def price_jump(old, new, threshold: float = 0.30) -> bool:
    """True when the relative change exceeds threshold. A price appearing from 0 counts as a jump."""
    if old is None or new is None:
        return False
    old, new, threshold = (Decimal(str(v)) for v in (old, new, threshold))
    if old == 0:
        return new != 0
    return abs(new - old) > abs(old) * threshold
