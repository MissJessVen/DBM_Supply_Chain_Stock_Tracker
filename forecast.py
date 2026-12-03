"""Quarterly demand history and a seasonal moving-average forecast with a hold-out test.

Forecast for the quarter after the snapshot =
    average of the last 4 quarters x seasonal index for that quarter,
where the seasonal index = mean of the same quarter in past years / mean of all
history, capped to [0.5, 2.0] so one bulk buy cannot swing the forecast.
The actual for that quarter is held out and compared with the forecast.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import SKU_ORDER, Settings
from .mathutil import round_half_up


def quarter_of(d) -> str:
    d = pd.Timestamp(d)
    return f"{d.year}-Q{(d.month - 1) // 3 + 1}"


def next_quarter(q: str) -> str:
    y, n = int(q[:4]), int(q[-1])
    return f"{y + 1}-Q1" if n == 4 else f"{y}-Q{n + 1}"


def quarter_range(start: str, end: str) -> list[str]:
    out, q = [], start
    while q <= end:
        out.append(q)
        q = next_quarter(q)
    return out


def demand_history(lines: pd.DataFrame, settings: Settings) -> tuple[pd.DataFrame, list[str], str]:
    """Units per SKU per quarter. Returns (table, history quarters, hold-out quarter)."""
    last_hist = quarter_of(settings.as_of)
    holdout = next_quarter(last_hist)
    hist = quarter_range(settings.history_start, last_hist)
    table = (lines.pivot_table(index="sku", columns="fiscal_quarter", values="quantity", aggfunc="sum")
             .reindex(index=SKU_ORDER, columns=hist + [holdout]).fillna(0.0))
    return table, hist, holdout


def build_forecast(lines: pd.DataFrame, settings: Settings) -> tuple[pd.DataFrame, list[str], str]:
    table, hist, holdout = demand_history(lines, settings)
    h = table[hist]
    ma_n, vol_n = settings.moving_average_quarters, settings.volatility_quarters
    same_q = [q for q in hist if q[-1] == holdout[-1]]

    f = pd.DataFrame(index=table.index)
    f["avg_last_4q"] = h[hist[-ma_n:]].mean(axis=1)
    f["std_last_8q"] = h[hist[-vol_n:]].std(axis=1, ddof=1)
    mean8 = h[hist[-vol_n:]].mean(axis=1)
    f["demand_cv_8q"] = (f["std_last_8q"] / mean8).where(mean8 > 0, 0.0)
    all_mean = h.mean(axis=1)
    f["seasonal_index"] = (h[same_q].mean(axis=1) / all_mean).where(all_mean > 0, 1.0).fillna(1.0)
    f["index_used"] = f["seasonal_index"].clip(settings.seasonal_index_floor, settings.seasonal_index_cap)
    f["forecast"] = [round_half_up(v) for v in f["avg_last_4q"] * f["index_used"]]
    f["actual"] = table[holdout]
    f["abs_error_pct"] = (np.abs(f["forecast"] - f["actual"]) / f["actual"]).where(f["actual"] > 0)
    f["demand_pattern"] = np.select([f["demand_cv_8q"] > 1, f["demand_cv_8q"] > 0.5],
                                    ["Lumpy", "Variable"], "Stable")
    return f.join(table[hist]), hist, holdout


def accuracy(forecast: pd.DataFrame, unit_cost: pd.Series) -> dict:
    """Value-weighted absolute error (WAPE) and bias of the hold-out forecast."""
    c = unit_cost.reindex(forecast.index)
    actual_value = (forecast["actual"] * c).sum()
    err = (forecast["forecast"] - forecast["actual"]) * c
    return {"wape_value": float(np.abs(err).sum() / actual_value),
            "bias_value": float(err.sum() / actual_value)}
