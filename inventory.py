"""Inventory policy: safety stock, reorder point, weeks of cover, status and suggested orders.

    d      = forecast weekly demand            (next-quarter forecast / 13)
    σd     = weekly demand std dev             (std dev of last 8 quarters / √13)
    LT     = lead time in weeks                (median tender-to-delivery)
    σLT    = lead-time std dev in weeks        ((P90 - median) / 1.2816)
    SS     = min( z·√(LT·σd² + d²·σLT²),  cap_weeks · d )   rounded up
    ROP    = d·LT + SS                                      rounded up
    order  = d·(LT + target cover) + SS − (on hand + on order), when position ≤ ROP
"""
from __future__ import annotations

import math
from pathlib import Path
from statistics import NormalDist

import pandas as pd

from .config import SKU_BY_CODE, SKU_ORDER, Settings
from .mathutil import roundup


def z_score(service_level: float) -> float:
    return NormalDist().inv_cdf(service_level)


def safety_stock(d: float, sd_d: float, lt: float, sd_lt: float, z: float, cap_weeks: float) -> tuple[float, float]:
    """Return (statistical safety stock, capped and rounded safety stock)."""
    stat = z * math.sqrt(lt * sd_d ** 2 + d ** 2 * sd_lt ** 2)
    return stat, roundup(min(stat, cap_weeks * d))


def stock_status(on_hand: float, position: float, d: float, ss: float, rop: float, cover: float,
                 overstock_weeks: float) -> str:
    if d == 0:
        return "No demand"
    if on_hand < ss:
        return "Below safety stock"
    if position <= rop:
        return "Reorder"
    if cover > overstock_weeks:
        return "Overstock"
    return "OK"


def load_stock_on_hand(path: str | Path) -> pd.Series:
    s = pd.read_csv(path).set_index("sku")["stock_on_hand"]
    return s.reindex(SKU_ORDER).fillna(0.0)


def stock_position(forecast: pd.DataFrame, suppliers: pd.DataFrame, po: pd.DataFrame,
                   on_hand: pd.Series, settings: Settings) -> pd.DataFrame:
    z = z_score(settings.service_level)
    wpq = settings.weeks_per_quarter
    on_order = po.groupby("sku")["open_qty"].sum()
    rows = []
    for code in SKU_ORDER:
        f, s = forecast.loc[code], suppliers.loc[code]
        d = f["forecast"] / wpq
        sd_d = f["std_last_8q"] / math.sqrt(wpq)
        lt, sd_lt = s["lead_time_weeks"], s["lead_time_sd_weeks"]
        soh = float(on_hand.get(code, 0.0))
        oo = float(on_order.get(code, 0.0))
        pos = soh + oo
        ss_stat, ss = safety_stock(d, sd_d, lt, sd_lt, z, settings.safety_stock_cap_weeks)
        rop = roundup(d * lt + ss)
        order = roundup(d * (lt + settings.target_cover_weeks) + ss - pos) if pos <= rop else 0.0
        cover = soh / d if d > 0 else float("nan")
        cost = s["unit_cost"]
        rows.append({
            "sku": code, "item": SKU_BY_CODE[code].item,
            "status": stock_status(soh, pos, d, ss, rop, cover, settings.overstock_weeks),
            "weeks_of_cover": cover, "lead_time_weeks": lt, "stock_on_hand": soh, "on_order": oo,
            "inventory_position": pos, "forecast_weekly_demand": d, "safety_stock": ss, "reorder_point": rop,
            "suggested_order_qty": order, "unit_cost": cost, "stock_value": soh * cost,
            "suggested_order_value": order * cost, "demand_pattern": f["demand_pattern"],
            "uom": SKU_BY_CODE[code].uom, "category": SKU_BY_CODE[code].category,
            "weekly_demand_sd": sd_d, "lead_time_sd_weeks": sd_lt, "statistical_safety_stock": ss_stat,
        })
    return pd.DataFrame(rows).set_index("sku")


def summary(pos: pd.DataFrame) -> dict:
    return {
        "below_safety_stock": int((pos["status"] == "Below safety stock").sum()),
        "reorder": int((pos["status"] == "Reorder").sum()),
        "overstock": int((pos["status"] == "Overstock").sum()),
        "stock_value": float(pos["stock_value"].sum()),
        "suggested_order_value": float(pos["suggested_order_value"].sum()),
    }
