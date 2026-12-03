"""Match PhilGEPS line items to the SKU catalogue and save the processed extract."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from .config import SKUS

PROCESSED_COLUMNS = [
    "sku", "fiscal_quarter", "procuring_entity", "published_date", "item_name", "quantity", "uom",
    "item_budget_php_thousands", "unit_budget_php", "awarded", "award_reference_no", "award_date",
    "notice_to_proceed_date", "contract_end_date", "contract_duration",
    "contract_amount_php_thousands", "awardee_organization_name",
]
OUTLIER_FACTOR = 5  # unit budget more than 5x off the SKU median = mis-keyed line


def match_skus(rows: pd.DataFrame) -> pd.DataFrame:
    """Return one row per (line item, SKU) match, with unit-price outliers removed."""
    li = rows[rows["item_name"].notna() & rows["quantity"].notna() & (rows["quantity"] > 0)].copy()
    li["_text"] = (li["item_name"].fillna("") + " | " + li["item_description"].fillna("")).str.upper()
    li["unit_budget_php"] = li["item_budget_php_thousands"] * 1000 / li["quantity"]

    out = []
    for sku in SKUS:
        m = li["_text"].str.contains(sku.include, regex=True) & li["uom"].isin(sku.uoms)
        if sku.exclude:
            m &= ~li["_text"].str.contains(sku.exclude, regex=True)
        if sku.require:
            m &= li["_text"].str.contains(sku.require, regex=True)
        s = li[m]
        med = s["unit_budget_php"].median()
        s = s[(s["unit_budget_php"] >= med / OUTLIER_FACTOR) & (s["unit_budget_php"] <= med * OUTLIER_FACTOR)]
        out.append(s.assign(sku=sku.code))
    return pd.concat(out, ignore_index=True)[PROCESSED_COLUMNS]


def save_processed(lines: pd.DataFrame, path: str | Path) -> None:
    lines.to_csv(path, index=False, date_format="%Y-%m-%d")


def load_processed(path: str | Path) -> pd.DataFrame:
    df = pd.read_csv(path, dtype={"award_reference_no": str})
    for c in ["published_date", "award_date", "notice_to_proceed_date", "contract_end_date"]:
        df[c] = pd.to_datetime(df[c])
    df["awarded"] = df["awarded"].astype(bool)
    df["award_reference_no"] = df["award_reference_no"].str.replace(r"\.0$", "", regex=True)
    return df
