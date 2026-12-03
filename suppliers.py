"""Supplier scorecard: concentration, prices, savings against budget and lead times."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import SKU_BY_CODE, SKU_ORDER, Settings
from .mathutil import round_half_up

Z_P90 = 1.2816  # standard normal z at the 90th percentile


def with_due_date(awards: pd.DataFrame) -> pd.DataFrame:
    """Delivery due = contract end date, else notice to proceed (or award) + contract duration."""
    a = awards.copy()
    dur = pd.to_timedelta(a["contract_duration"], unit="D")
    a["due_date"] = (a["contract_end_date"]
                     .fillna(a["notice_to_proceed_date"] + dur)
                     .fillna(a["award_date"] + dur))
    a["unit_price_php"] = a["contract_amount_php_thousands"] * 1000 / a["quantity"]
    return a


def awards_as_of(lines: pd.DataFrame, settings: Settings) -> pd.DataFrame:
    a = with_due_date(lines[lines["awarded"]])
    return a[a["award_date"] <= pd.Timestamp(settings.as_of)]


def _within_year(days: pd.Series) -> pd.Series:
    return days[(days >= 0) & (days <= 365)]


def _median_if(s: pd.Series, n: int = 3):
    return round(float(s.median()), 2) if len(s) >= n else np.nan


def risk_flag(top_share: float, top3_share: float, n_suppliers: int, settings: Settings) -> str:
    if top_share >= settings.high_risk_top_share or n_suppliers < settings.high_risk_min_suppliers:
        return "High"
    if top3_share >= settings.medium_risk_top3_share:
        return "Medium"
    return "Low"


def scorecard(lines: pd.DataFrame, settings: Settings) -> pd.DataFrame:
    awards = awards_as_of(lines, settings)
    rows = []
    for code in SKU_ORDER:
        x = awards[awards["sku"] == code]
        spend = x.groupby("awardee_organization_name")["contract_amount_php_thousands"].sum().sort_values(ascending=False)
        lead = _within_year((x["due_date"] - x["published_date"]).dt.days)
        saving = 1 - x["contract_amount_php_thousands"] / x["item_budget_php_thousands"]
        price = x["unit_price_php"][x["unit_price_php"] > 0]
        yr = x["award_date"].dt.year
        top_share = float(spend.iloc[0] / spend.sum())
        top3 = float(spend.iloc[:3].sum() / spend.sum())
        lt_med, lt_p90 = float(lead.median()), float(lead.quantile(0.9))
        p23, p25 = _median_if(price[yr == 2023]), _median_if(price[yr == 2025])
        p_all = round(float(price.median()), 2)
        rows.append({
            "sku": code, "item": SKU_BY_CODE[code].item,
            "single_source_risk": risk_flag(top_share, top3, spend.size, settings),
            "top_supplier": spend.index[0].title(), "top_supplier_share": round(top_share, 4),
            "top3_share": round(top3, 4), "suppliers": int(spend.size), "awards": int(len(x)),
            "lead_time_median_days": lt_med, "lead_time_p90_days": round_half_up(lt_p90),
            "lead_time_weeks": round_half_up(lt_med / 7, 1),
            "lead_time_sd_weeks": round_half_up(max(round_half_up(lt_p90) - lt_med, 0) / Z_P90 / 7, 1),
            "tender_to_award_days": float(_within_year((x["award_date"] - x["published_date"]).dt.days).median()),
            "award_to_delivery_days": float(_within_year((x["due_date"] - x["award_date"]).dt.days).median()),
            "unit_price_2023": p23, "unit_price_2025": p25,
            "unit_cost": p25 if not np.isnan(p25) else p_all,
            "price_change_2023_25": (p25 / p23 - 1) if not (np.isnan(p23) or np.isnan(p25)) else np.nan,
            "unit_price_all_years": p_all,
            "budget_unit_price": round(float(lines.loc[lines["sku"] == code, "unit_budget_php"].median()), 2),
            "median_saving_vs_budget": round(float(saving[(saving > -1) & (saving < 1)].median()), 4),
            "awarded_spend_php_m": round(float(x["contract_amount_php_thousands"].sum()) / 1000, 2),
        })
    return pd.DataFrame(rows).set_index("sku")


def top_suppliers(lines: pd.DataFrame, settings: Settings, n: int = 10) -> pd.DataFrame:
    awards = awards_as_of(lines, settings)
    t = (awards.groupby("awardee_organization_name")
         .agg(skus_supplied=("sku", "nunique"), awards=("sku", "size"), value=("contract_amount_php_thousands", "sum"))
         .sort_values("value", ascending=False).head(n))
    total = awards["contract_amount_php_thousands"].sum()
    t["awarded_value_php_m"] = (t.pop("value") / 1000).round(2)
    t["share_of_tracked_spend"] = t["awarded_value_php_m"] / round(total / 1000, 2)
    t.index = t.index.str.title()
    t.index.name = "supplier"
    return t.reset_index()
