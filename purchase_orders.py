"""Open purchase-order register built from contract awards, with goods receipts applied."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from .config import Settings
from .suppliers import with_due_date

DUE_SOON_DAYS = 14


def _office(name: str) -> str:
    return (name.replace("DEPARTMENT OF EDUCATION - ", "")
                .replace("DEPARTMENT OF EDUCATION", "DepEd Central Office").title())


def po_status(open_qty: float, days_to_due: float) -> str:
    if open_qty <= 0:
        return "Closed"
    if days_to_due < 0:
        return "Check receipt"   # past due with no receipt recorded
    if days_to_due <= DUE_SOON_DAYS:
        return "Due in 14 days"
    return "Open"


def load_receipts(path: str | Path | None) -> pd.Series:
    """Goods receipts by PO reference (PhilGEPS has none; enter them in the CSV)."""
    if path is None or not Path(path).exists():
        return pd.Series(dtype=float)
    r = pd.read_csv(path, dtype={"po_ref": str})
    return r.groupby("po_ref")["received_qty"].sum() if len(r) else pd.Series(dtype=float)


def register(lines: pd.DataFrame, settings: Settings, receipts: pd.Series | None = None) -> pd.DataFrame:
    asof = pd.Timestamp(settings.as_of)
    a = with_due_date(lines[lines["awarded"]])
    a = a[(a["award_date"] <= asof) &
          ((a["award_date"] >= pd.Timestamp(settings.po_window_start)) | (a["due_date"] > asof))]
    a = a.sort_values(["due_date", "award_reference_no"])

    po = pd.DataFrame({
        "po_ref": a["award_reference_no"].astype(str).values,
        "sku": a["sku"].values,
        "supplier": a["awardee_organization_name"].str.title().values,
        "due_date": a["due_date"].values,
        "qty_ordered": a["quantity"].values,
        "unit_price": (a["contract_amount_php_thousands"] * 1000 / a["quantity"]).round(2).values,
        "budget_abc": (a["item_budget_php_thousands"] * 1000).round(2).values,
        "award_date": a["award_date"].values,
        "buying_office": a["procuring_entity"].map(_office).values,
    })
    rec = receipts if receipts is not None else pd.Series(dtype=float)
    po["received_qty"] = po["po_ref"].map(rec).fillna(0.0)
    po["open_qty"] = (po["qty_ordered"] - po["received_qty"]).clip(lower=0)
    po["days_to_due"] = (po["due_date"] - asof).dt.days
    po["status"] = [po_status(q, d) for q, d in zip(po["open_qty"], po["days_to_due"])]
    po["po_value"] = po["qty_ordered"] * po["unit_price"]
    po["open_value"] = po["open_qty"] * po["unit_price"]
    po["saving_vs_budget"] = (1 - po["po_value"] / po["budget_abc"]).where(po["budget_abc"] > 0)
    return po[["po_ref", "sku", "supplier", "status", "due_date", "days_to_due", "qty_ordered", "received_qty",
               "open_qty", "unit_price", "po_value", "open_value", "budget_abc", "saving_vs_budget",
               "award_date", "buying_office"]]


def summary(po: pd.DataFrame) -> dict:
    return {
        "open_po_value": float(po["open_value"].sum()),
        "committed_vs_budget": float(po["po_value"].sum() / po["budget_abc"].sum() - 1),
        "check_receipt": int((po["status"] == "Check receipt").sum()),
        "due_in_14_days": int((po["status"] == "Due in 14 days").sum()),
    }
