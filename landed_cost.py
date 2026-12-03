"""Landed-cost check: what factory (FOB) price would importing direct need to beat?

    landed cost  = FOB (USD) x FX x factor
    factor       = (1 + freight & insurance %) x (1 + duty %) + brokerage % + inland %
    break-even   = local unit price / (FX x factor)
    target FOB   = break-even x (1 - negotiation margin)

All cost rates are expressed as % of FOB value (duty as % of CIF).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from .config import SKU_BY_CODE, Settings


def factor(freight_ins: float, duty: float, brokerage: float, inland: float) -> float:
    return (1 + freight_ins) * (1 + duty) + brokerage + inland


def load_assumptions(path: str | Path) -> pd.DataFrame:
    return pd.read_csv(path).set_index("sku")


def landed_cost(assumptions: pd.DataFrame, suppliers: pd.DataFrame, settings: Settings) -> pd.DataFrame:
    fx = settings.fx_php_per_usd
    rows = []
    for code, a in assumptions.iterrows():
        local = float(suppliers.loc[code, "unit_cost"])
        k = factor(a["freight_insurance_pct"], a["duty_pct"], a["brokerage_port_pct"], a["inland_pct"])
        breakeven = local / (fx * k)
        target = breakeven * (1 - settings.negotiation_margin)
        quote = a.get("supplier_quote_usd", np.nan)
        fob = quote if pd.notna(quote) else target
        landed = fob * fx * k
        rows.append({
            "sku": code, "item": SKU_BY_CODE[code].item, "local_unit_price": local,
            "freight_insurance_pct": a["freight_insurance_pct"], "duty_pct": a["duty_pct"],
            "brokerage_port_pct": a["brokerage_port_pct"], "inland_pct": a["inland_pct"],
            "landed_cost_factor": k, "breakeven_fob_usd": breakeven, "target_fob_usd": target,
            "supplier_quote_usd": quote, "fob_used_usd": fob, "landed_cost": landed,
            "saving_vs_local": local - landed, "saving_pct": (local - landed) / local,
        })
    return pd.DataFrame(rows).set_index("sku")
