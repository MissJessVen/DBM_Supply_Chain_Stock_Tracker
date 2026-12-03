"""Spreadsheet-style rounding, so results match ROUND / ROUNDUP in Excel and Sheets."""
from __future__ import annotations

import math
from decimal import ROUND_HALF_UP, Decimal


def round_half_up(x: float, digits: int = 0) -> float:
    """Excel ROUND: halves go away from zero (Python's round() goes to even)."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return x
    q = Decimal(1).scaleb(-digits)
    return float(Decimal(repr(x)).quantize(q, rounding=ROUND_HALF_UP))


def roundup(x: float) -> float:
    """Excel ROUNDUP(x, 0) for non-negative x."""
    return float(math.ceil(round(x, 9)))
