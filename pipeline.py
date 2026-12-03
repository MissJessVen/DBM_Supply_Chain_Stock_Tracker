"""End-to-end build: processed line items -> every tracker table."""
from __future__ import annotations

from pathlib import Path

from . import forecast as fc
from . import inventory, landed_cost, purchase_orders, suppliers
from .config import Settings
from .extract import load_processed

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PROCESSED = ROOT / "data" / "processed" / "sku_lines.csv"
DEFAULT_INPUTS = ROOT / "data" / "inputs"


def run(settings: Settings = Settings(), processed: Path = DEFAULT_PROCESSED, inputs: Path = DEFAULT_INPUTS) -> dict:
    lines = load_processed(processed)
    forecast, history, holdout = fc.build_forecast(lines, settings)
    sup = suppliers.scorecard(lines, settings)
    receipts = purchase_orders.load_receipts(inputs / "po_receipts.csv")
    po = purchase_orders.register(lines, settings, receipts)
    on_hand = inventory.load_stock_on_hand(inputs / "stock_on_hand.csv")
    stock = inventory.stock_position(forecast, sup, po, on_hand, settings)
    landed = landed_cost.landed_cost(landed_cost.load_assumptions(inputs / "landed_cost_assumptions.csv"), sup, settings)
    return {
        "settings": settings, "lines": lines, "history": history, "holdout": holdout,
        "forecast": forecast, "accuracy": fc.accuracy(forecast, sup["unit_cost"]),
        "suppliers": sup, "top_suppliers": suppliers.top_suppliers(lines, settings),
        "po": po, "po_summary": purchase_orders.summary(po),
        "stock": stock, "inventory_summary": inventory.summary(stock), "landed": landed,
    }
