"""Write the tracker to Excel, CSV and a Markdown summary."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

PESO, PESO2, INT, D1, D2, PCT, PCT1, USD, DATE = (
    '"₱"#,##0', '"₱"#,##0.00', "#,##0", "0.0", "0.00", "0%", "0.0%", '"$"#,##0.00', "d mmm yyyy")
HEADER_FILL = PatternFill("solid", fgColor="F3F3F3")
TITLE = Font(bold=True, size=14)
NOTE = Font(italic=True, color="666666")
LABEL = Font(color="666666")
BIG = Font(bold=True, size=13)
FILLS = {"red": ("FDE2E1", "9B1C1C"), "orange": ("FDEBD3", "8A4B08"), "yellow": ("FEF6D3", "7A5C00"),
         "green": ("DFF3E4", "1E6B34"), "blue": ("DCEBFB", "1D4F91"), "gray": (None, "777777")}

# (column, header, number format, width)
STOCK_COLS = [
    ("item", "Item", None, 32), ("status", "Status", None, 18), ("weeks_of_cover", "Weeks of cover", D1, 10),
    ("lead_time_weeks", "Lead time, weeks", D1, 10), ("stock_on_hand", "Stock on hand (scenario)", INT, 12),
    ("on_order", "On order (open POs)", INT, 12), ("inventory_position", "Inventory position", INT, 12),
    ("forecast_weekly_demand", "Forecast weekly demand", INT, 12), ("safety_stock", "Safety stock", INT, 12),
    ("reorder_point", "Reorder point", INT, 12), ("suggested_order_qty", "Suggested order qty", INT, 12),
    ("unit_cost", "Unit cost", PESO2, 12), ("stock_value", "Stock value", PESO, 14),
    ("suggested_order_value", "Suggested order value", PESO, 14), ("demand_pattern", "Demand pattern", None, 10),
    ("uom", "UOM", None, 9), ("category", "Category", None, 20), ("weekly_demand_sd", "Weekly demand σ", INT, 11),
    ("lead_time_sd_weeks", "Lead-time σ, weeks", D1, 10), ("statistical_safety_stock", "Statistical safety stock", INT, 12)]
SUPPLIER_COLS = [
    ("item", "Item", None, 32), ("single_source_risk", "Single-source risk", None, 11),
    ("top_supplier", "Top supplier", None, 34), ("top_supplier_share", "Top supplier share", PCT, 10),
    ("top3_share", "Top 3 share", PCT, 9), ("suppliers", "Suppliers", INT, 9), ("awards", "Awards", INT, 8),
    ("lead_time_median_days", "Lead time, median days", INT, 10), ("lead_time_p90_days", "Lead time, P90 days", INT, 10),
    ("lead_time_weeks", "Lead time, weeks", D1, 9), ("lead_time_sd_weeks", "Lead-time σ, weeks", D1, 9),
    ("tender_to_award_days", "Tender → award, days", INT, 10), ("award_to_delivery_days", "Award → delivery, days", INT, 10),
    ("unit_price_2023", "Unit price 2023", PESO2, 12), ("unit_price_2025", "Unit price 2025", PESO2, 12),
    ("unit_cost", "Unit cost used", PESO2, 12), ("price_change_2023_25", "Price change 2023→25", PCT1, 10),
    ("unit_price_all_years", "Unit price, all years", PESO2, 12), ("budget_unit_price", "Budget (ABC) unit price", PESO2, 12),
    ("median_saving_vs_budget", "Median saving vs budget", PCT1, 10), ("awarded_spend_php_m", "Awarded spend, ₱M", "#,##0.00", 11)]
PO_COLS = [
    ("po_ref", "PO / award ref", None, 12), ("sku", "SKU", None, 10), ("supplier", "Supplier", None, 38),
    ("status", "Status", None, 15), ("due_date", "Due date", DATE, 12), ("days_to_due", "Days to due", INT, 8),
    ("qty_ordered", "Qty ordered", INT, 11), ("received_qty", "Received qty", INT, 10), ("open_qty", "Open qty", INT, 11),
    ("unit_price", "Unit price", PESO2, 12), ("po_value", "PO value", PESO, 14), ("open_value", "Open value", PESO, 14),
    ("budget_abc", "Budget (ABC)", PESO, 14), ("saving_vs_budget", "Saving vs budget", PCT1, 9),
    ("award_date", "Award date", DATE, 12), ("buying_office", "Buying office", None, 40)]
LANDED_COLS = [
    ("item", "Item", None, 30), ("local_unit_price", "Local unit price", PESO2, 13),
    ("freight_insurance_pct", "Freight & insurance, % of FOB", PCT1, 11), ("duty_pct", "Duty, % of CIF", PCT1, 9),
    ("brokerage_port_pct", "Brokerage & port, % of FOB", PCT1, 11), ("inland_pct", "Inland delivery, % of FOB", PCT1, 10),
    ("landed_cost_factor", "Landed-cost factor", "0.000", 9), ("breakeven_fob_usd", "Break-even FOB, USD", USD, 11),
    ("target_fob_usd", "Target FOB, USD", USD, 11), ("supplier_quote_usd", "Supplier quote, USD", USD, 11),
    ("fob_used_usd", "FOB used, USD", USD, 11), ("landed_cost", "Landed cost", PESO2, 13),
    ("saving_vs_local", "Saving vs local", PESO2, 12), ("saving_pct", "Saving %", PCT1, 9)]


def _write_table(ws, df: pd.DataFrame, cols, top: int, index_header: str | None = None) -> tuple[int, int]:
    """Write df under a filled header row at `top`. Returns (first, last) data row."""
    spec = ([("__index__", index_header, None, 11)] if index_header else []) + list(cols)
    for j, (_, head, _, width) in enumerate(spec, 1):
        c = ws.cell(row=top, column=j, value=head)
        c.fill, c.font = HEADER_FILL, Font(bold=True)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.column_dimensions[get_column_letter(j)].width = width
    for i, (idx, row) in enumerate(df.iterrows()):
        r = top + 1 + i
        for j, (key, _, fmt, _) in enumerate(spec, 1):
            v = idx if key == "__index__" else row[key]
            if isinstance(v, pd.Timestamp):
                v = v.to_pydatetime()
            if v is not None and not isinstance(v, str) and pd.isna(v):
                v = None
            c = ws.cell(row=r, column=j, value=v)
            if fmt:
                c.number_format = fmt
    return top + 1, top + len(df)


def _kpis(ws, row: int, items: list[tuple[str, object, str | None]]) -> None:
    for j, (label, value, fmt) in enumerate(items, 1):
        ws.cell(row=row, column=j, value=label).font = LABEL
        ws.cell(row=row, column=j).alignment = Alignment(wrap_text=True, vertical="bottom")
        c = ws.cell(row=row + 1, column=j, value=value)
        c.font = BIG
        if fmt:
            c.number_format = fmt


def _status_colors(ws, rng: str, mapping: dict[str, str]) -> None:
    first = rng.split(":")[0]
    for text, color in mapping.items():
        fill, font = FILLS[color]
        ws.conditional_formatting.add(rng, FormulaRule(
            formula=[f'{first}="{text}"'],
            fill=PatternFill("solid", fgColor=fill) if fill else None,
            font=Font(color=font, bold=color in ("red", "orange"))))


def write_excel(path: Path, r: dict) -> None:
    s, pos, fc, po, sup = r["settings"], r["stock"], r["forecast"], r["po"], r["suppliers"]
    inv, pos_sum, acc = r["inventory_summary"], r["po_summary"], r["accuracy"]
    wb = Workbook()

    ws = wb.active
    ws.title = "Stock Position"
    ws["A1"] = f"Stock position: DepEd supplies & equipment (PhilGEPS), snapshot as at {s.as_of:%d %b %Y}"
    ws["A1"].font = TITLE
    _kpis(ws, 2, [("As-of date", pd.Timestamp(s.as_of).to_pydatetime(), DATE), ("Service level", s.service_level, PCT),
                  ("Target cover, weeks", s.target_cover_weeks, None), ("Overstock above, weeks", s.overstock_weeks, None),
                  ("Safety stock cap, weeks", s.safety_stock_cap_weeks, None),
                  ("Below safety stock", inv["below_safety_stock"], None), ("Reorder now", inv["reorder"], None),
                  ("Stock value", inv["stock_value"], PESO), ("Open PO value", pos_sum["open_po_value"], PESO)])
    a, b = _write_table(ws, pos, STOCK_COLS, 5, "SKU")
    _status_colors(ws, f"C{a}:C{b}", {"Below safety stock": "red", "Reorder": "orange", "Overstock": "blue", "OK": "green"})
    ws.conditional_formatting.add(f"D{a}:D{b}", FormulaRule(formula=[f"D{a}<E{a}"], font=Font(color="C0262D", bold=True)))
    ws.cell(row=b + 2, column=1, value="Stock on hand is a scenario input (data/inputs/stock_on_hand.csv); "
            "PhilGEPS holds no inventory. Everything else comes from the PhilGEPS records.").font = NOTE
    ws.freeze_panes = "B6"

    wf = wb.create_sheet("Forecast")
    wf["A1"] = "Demand history & forecast: units per quarter, all DepEd offices combined"
    wf["A1"].font = TITLE
    _kpis(wf, 2, [(f"Forecast error, value-weighted ({r['holdout']})", acc["wape_value"], PCT),
                  ("Bias (+ = over-forecast)", acc["bias_value"], PCT)])
    cols = [("item", "Item", None, 32), ("forecast", f"Forecast {r['holdout']}", INT, 12),
            ("actual", f"Actual {r['holdout']}", INT, 12), ("abs_error_pct", "Abs error %", PCT, 9),
            ("avg_last_4q", "Avg last 4 quarters", INT, 12), ("std_last_8q", "Std dev last 8 quarters", INT, 12),
            ("demand_cv_8q", "Demand CV, 8 quarters", D2, 9), ("seasonal_index", "Seasonal index", D2, 9),
            ("index_used", "Index used (capped)", D2, 9), ("demand_pattern", "Demand pattern", None, 10)]
    cols += [(q, q, INT, 11) for q in r["history"]]
    fcx = fc.assign(item=[pos.loc[k, "item"] for k in fc.index])
    _write_table(wf, fcx, cols, 5, "SKU")
    wf.freeze_panes = "B6"

    wp = wb.create_sheet("PO Register")
    wp["A1"] = (f"Purchase orders: awards for tracked SKUs dated {s.po_window_start:%d %b} – {s.as_of:%d %b %Y}, "
                "or older and not yet due")
    wp["A1"].font = TITLE
    _kpis(wp, 2, [("Open PO value", pos_sum["open_po_value"], PESO), ("Committed vs budget", pos_sum["committed_vs_budget"], PCT1),
                  ("Check receipt", pos_sum["check_receipt"], None), ("Due in 14 days", pos_sum["due_in_14_days"], None)])
    a, b = _write_table(wp, po.set_index(pd.RangeIndex(len(po))), PO_COLS, 5)
    _status_colors(wp, f"D{a}:D{b}", {"Check receipt": "red", "Due in 14 days": "yellow", "Open": "green", "Closed": "gray"})
    wp.freeze_panes = "B6"

    wsu = wb.create_sheet("Suppliers")
    wsu["A1"] = "Suppliers, prices & lead times: PhilGEPS awards for tracked SKUs"
    wsu["A1"].font = TITLE
    wsu["A2"] = ("Lead time = tender published → delivery due. Risk is High if the top supplier holds ≥50% of awarded "
                 "value or there are fewer than 3 suppliers; Medium if the top 3 hold ≥75%.")
    wsu["A2"].font = NOTE
    a, b = _write_table(wsu, sup, SUPPLIER_COLS, 4, "SKU")
    _status_colors(wsu, f"C{a}:C{b}", {"High": "red", "Medium": "orange", "Low": "green"})
    t0 = b + 3
    wsu.cell(row=t0, column=1, value="Top 10 suppliers by awarded value, tracked SKUs").font = Font(bold=True)
    _write_table(wsu, r["top_suppliers"].set_index(pd.RangeIndex(1, len(r["top_suppliers"]) + 1)),
                 [("supplier", "Supplier", None, 32), ("skus_supplied", "SKUs supplied", INT, 11), ("awards", "Awards", INT, 8),
                  ("awarded_value_php_m", "Awarded value, ₱M", "#,##0.00", 12), ("share_of_tracked_spend", "Share of tracked spend", PCT1, 12)],
                 t0 + 1, "Rank")
    wsu.freeze_panes = "B5"

    wl = wb.create_sheet("Landed Cost")
    wl["A1"] = "Landed-cost check: could importing direct beat current local contract prices?"
    wl["A1"].font = TITLE
    _kpis(wl, 2, [("FX, PHP per USD (placeholder)", s.fx_php_per_usd, D2), ("Negotiation target below break-even", s.negotiation_margin, PCT)])
    a, b = _write_table(wl, r["landed"], LANDED_COLS, 5, "SKU")
    wl.cell(row=b + 2, column=1, value="Cost rates and FX are placeholders (data/inputs/landed_cost_assumptions.csv): "
            "replace with a forwarder quote, the HS-code duty rate and a current FX rate.").font = NOTE
    wl.freeze_panes = "B6"

    wb.save(path)


def write_csvs(out: Path, r: dict) -> None:
    r["stock"].to_csv(out / "stock_position.csv", float_format="%.4f")
    r["forecast"].to_csv(out / "forecast.csv", float_format="%.4f")
    r["po"].to_csv(out / "po_register.csv", index=False, float_format="%.4f", date_format="%Y-%m-%d")
    r["suppliers"].to_csv(out / "suppliers.csv", float_format="%.4f")
    r["top_suppliers"].to_csv(out / "top_suppliers.csv", index=False, float_format="%.4f")
    r["landed"].to_csv(out / "landed_cost.csv", float_format="%.4f")


def _n(x: float, d: int = 0) -> str:
    return f"{x:,.{d}f}"


def markdown_summary(r: dict) -> str:
    s, pos, inv, pos_sum, acc = r["settings"], r["stock"], r["inventory_summary"], r["po_summary"], r["accuracy"]
    lines = [f"## Stock position as at {s.as_of:%d %b %Y}", "",
             f"- **{inv['below_safety_stock']}** SKUs below safety stock, **{inv['reorder']}** to reorder, "
             f"**{inv['overstock']}** overstocked",
             f"- Stock value ₱{_n(inv['stock_value'])}; open PO value ₱{_n(pos_sum['open_po_value'])}; "
             f"committed spend {pos_sum['committed_vs_budget']:+.1%} vs approved budget",
             f"- {pos_sum['check_receipt']} POs past due with no receipt recorded; {pos_sum['due_in_14_days']} due in the next 14 days",
             f"- Forecast test on {r['holdout']}: value-weighted error {acc['wape_value']:.0%}, bias {acc['bias_value']:+.0%}",
             "", "| SKU | Item | Status | Weeks of cover | Lead time (wks) | On hand | On order | Safety stock | Reorder point | Suggested order |",
             "|---|---|---|--:|--:|--:|--:|--:|--:|--:|"]
    for k, p in pos.iterrows():
        lines.append(f"| {k} | {p['item']} | {p['status']} | {p['weeks_of_cover']:.1f} | {p['lead_time_weeks']:.1f} | "
                     f"{_n(p['stock_on_hand'])} | {_n(p['on_order'])} | {_n(p['safety_stock'])} | "
                     f"{_n(p['reorder_point'])} | {_n(p['suggested_order_qty'])} |")
    return "\n".join(lines) + "\n"
