# Supply Chain Stock Tracker

A working stock and procurement tracker in Python, built as a portfolio piece for a **Supply Chain Manager** role
(end-to-end procurement, purchasing plans from forecasts, reorder points and safety stock, PO tracking,
supplier negotiation, landed cost and reporting to Finance).

It runs on **real public procurement records**, not made-up numbers: 19 quarterly extracts of Philippine
Department of Education (DepEd) purchasing from PhilGEPS, the government e-procurement system, 2021–2025.
DepEd's nationwide buying is treated as one demand stream, as if one central buyer stocked these items for every office.

```
raw PhilGEPS CSVs ─► clean & de-duplicate ─► match line items to 15 SKUs ─► demand history & forecast
                                                                     ├─► supplier scorecard & lead times
                                                                     ├─► open PO register
                                                                     └─► safety stock, reorder point, status,
                                                                         suggested orders, landed cost
                                                                               │
                                                     output/stock_tracker.xlsx + CSVs + summary.md
```

## What it shows

| Job requirement | Where it is in this project |
|---|---|
| Purchasing plans from the latest sales forecast | `forecast.py` → forecast weekly demand → suggested order qty |
| Stock on hand and on order vs forecast, by SKU | `inventory.py` → inventory position, weeks of cover, status |
| Reorder points, safety stock, weeks-of-cover targets | `inventory.py`, settings in `config.py` |
| Raise and track POs; check receipts against POs | `purchase_orders.py` → open qty, days to due, *Check receipt* flag |
| Negotiate price; find savings in unit cost, freight and duty | `suppliers.py` (price trend, saving vs budget), `landed_cost.py` |
| Landed-cost models by SKU | `landed_cost.py` → break-even and target FOB per SKU |
| Reduce single-source risk | `suppliers.py` → top-supplier and top-3 share, risk flag |
| Report committed spend vs budget to Finance | PO register → open PO value, committed vs approved budget |
| Weekly report on stock, open POs and risks | `output/summary.md`, headline rows of each Excel tab |

## Results (snapshot as at 30 Sep 2025)

- **3** SKUs below safety stock, **3** to reorder, **2** overstocked
- Stock value ₱58,316,762; open PO value ₱80,861,948; committed spend 9.2% under approved budget
- 12 POs past due with no receipt recorded; 7 due in the next 14 days
- Forecast test on the held-out 2025-Q4: value-weighted error 646%, bias +637% (see *Findings*)

| SKU | Item | Status | Weeks of cover | Lead time (wks) | On hand | On order | Safety stock | Reorder point | Suggested order |
|---|---|---|--:|--:|--:|--:|--:|--:|--:|
| BOND-A4 | Bond paper, A4 | OK | 15.8 | 5.7 | 30,000 | 0 | 15,172 | 25,982 | 0 |
| BOND-LGL | Bond paper, long (8.5x13) | Overstock | 34.4 | 4.2 | 1,600 | 0 | 373 | 569 | 0 |
| INK-BTL | Printer ink, refill bottle | Reorder | 9.1 | 4.7 | 250 | 0 | 220 | 350 | 319 |
| TONER | Toner cartridge | Below safety stock | 4.8 | 6.7 | 85 | 180 | 141 | 260 | 0 |
| BALLPEN | Ballpoint pen | OK | 14.9 | 5.6 | 100 | 0 | 54 | 92 | 0 |
| CORRTAPE | Correction tape | Reorder | 9.2 | 5.6 | 210 | 0 | 183 | 311 | 283 |
| FOLDER | Folder, long | OK | 14.1 | 3.9 | 260 | 0 | 148 | 220 | 0 |
| LAPTOP | Laptop computer | Below safety stock | 4.8 | 4.9 | 460 | 14 | 761 | 1,227 | 1,514 |
| PRINTER | Printer, inkjet / multifunction | OK | 12.4 | 4.7 | 130 | 22 | 84 | 134 | 0 |
| PROJ | Projector | Overstock | 34.7 | 4.9 | 24 | 0 | 6 | 10 | 0 |
| TV | Smart / LED TV | Reorder | 9.1 | 6.0 | 590 | 5 | 517 | 905 | 826 |
| MILK | Milk, ready-to-drink pack (feeding) | Below safety stock | 4.8 | 11.3 | 490,000 | 996,270 | 817,325 | 1,971,797 | 1,302,852 |
| RICE-IFR | Iron-fortified rice pack (feeding) | OK | 10.3 | 22.1 | 430,000 | 2,989,268 | 334,311 | 1,257,843 | 0 |
| POLO | Polo / T-shirt (event garment) | OK | 8.5 | 3.4 | 3,200 | 1,422 | 2,799 | 4,074 | 0 |
| TARP | Tarpaulin print | OK | 10.3 | 3.7 | 230 | 160 | 178 | 261 | 0 |

The full workbook is in [`output/stock_tracker.xlsx`](output/stock_tracker.xlsx): Stock Position, Forecast,
PO Register, Suppliers and Landed Cost.

## Findings

- **Prices moved a lot.** Laptops: median award ₱35,000 in 2025 vs ₱44,698 in 2023 (−22%). Toner: ₱3,454 vs ₱5,575 (−38%).
  Correction tape went the other way (+43%).
- **Four SKUs carry high single-source risk**: ink refills (one supplier holds 57% of awarded value), long bond paper,
  correction tape and laptops, where a single contract made up 54% of all laptop spend.
- **Lead times**: office supplies take about 4–7 weeks from tender to delivery; feeding-program rice about 22 weeks,
  because those contracts deliver in stages across the feeding cycle.
- **Government demand is lumpy.** 14 of 15 SKUs have a quarter-to-quarter coefficient of variation above 0.5.
  An uncapped statistical safety stock would hold years of cover for some items, so safety stock is capped in weeks of demand.
- **The forecast misses badly on the hold-out quarter.** DepEd buying dropped sharply in late 2025, and a moving
  average lags a structural drop. A statistical forecast needs a planner override when budget signals change.

## How it works

**Cleaning** (`clean.py`). 221,302 rows load from 19 files. Each 2021 file also repeats about 10,000 rows of 2024-Q4,
so every quarter is kept only from the file named for it, leaving 165,578 rows. The 2021 files hold tender notices
only (no line items or awards), and there is no 2022-Q1 file, so demand history starts at 2022-Q2.

**SKU matching** (`extract.py`, rules in `config.py`). Line items are matched to 15 recurring items by keyword rules on
item name and description, with one unit of measure each. Lines whose unit budget is more than 5× off the SKU median are
dropped as mis-keyed. Result: 3,064 line items, 1,438 with awards.

**Forecast** (`forecast.py`). Average of the last 4 quarters × a seasonal index for the target quarter
(same-quarter mean ÷ all-history mean, capped at 0.5–2.0). The quarter after the snapshot is held out and scored
with a value-weighted absolute error and bias.

**Inventory policy** (`inventory.py`), with *d* = forecast weekly demand and *LT* = lead time in weeks:

```
σd   = std dev of the last 8 quarters / √13
σLT  = (P90 lead time − median lead time) / 1.2816
SS   = min( z · √(LT·σd² + d²·σLT²),  cap_weeks · d )          rounded up
ROP  = d · LT + SS                                               rounded up
order-up-to = d · (LT + target cover) + SS;  order = order-up-to − (on hand + on order) when position ≤ ROP
status: Below safety stock → Reorder → Overstock (cover > 26 wks) → OK
```

**Suppliers & lead times** (`suppliers.py`). Lead time = tender published → delivery due (contract end date, else notice
to proceed or award date + contract duration). Unit cost = 2025 median award price, or the all-years median where
2025 has fewer than 3 awards.

**Purchase orders** (`purchase_orders.py`). Awards dated 1 Aug–30 Sep 2025, plus older awards not yet due at the
snapshot. PhilGEPS records no deliveries, so receipts go in `data/inputs/po_receipts.csv`; until then a PO past its
due date shows *Check receipt* and still counts as on order.

**Landed cost** (`landed_cost.py`). For six importable items: landed cost = FOB × FX × factor, where factor =
(1 + freight & insurance) × (1 + duty) + brokerage + inland. Break-even FOB is the highest factory price at which
importing still matches the local award price; the target FOB sits a negotiation margin below it.

## What is real and what is not

| Real (from PhilGEPS) | Scenario / placeholder |
|---|---|
| Demand, prices, budgets, suppliers, award and delivery dates, open POs | Stock on hand (`data/inputs/stock_on_hand.csv`), chosen to show each status |
| | Landed-cost rates and the FX rate (`data/inputs/landed_cost_assumptions.csv`, `config.py`): not sourced |
| | Policy settings: service level 95%, target cover 8 weeks, overstock 26 weeks, safety-stock cap 8 weeks |

## Quick start

```bash
pip install -r requirements.txt
python -m stock_tracker build                       # writes output/stock_tracker.xlsx, CSVs and summary.md
python -m stock_tracker build --service-level 0.98 --target-cover 6
pytest
```

To rebuild the processed extract from the raw quarterly CSVs, put them in `data/raw/` (see `data/README.md`), then:

```bash
python -m stock_tracker extract --raw data/raw
```

## Project layout

```
stock_tracker/
  config.py           settings and the SKU catalogue (keyword rules)
  clean.py            load raw quarterly files, remove overlap between files, parse types
  extract.py          match line items to SKUs, drop outliers, save/load the processed extract
  forecast.py         demand history, seasonal moving average, hold-out accuracy
  suppliers.py        supplier concentration, prices, savings vs budget, lead times
  purchase_orders.py  open PO register and receipt status
  inventory.py        safety stock, reorder point, weeks of cover, status, suggested orders
  landed_cost.py      landed-cost factor, break-even and target FOB
  report.py           Excel workbook, CSVs and Markdown summary
  pipeline.py         runs everything; __main__.py is the command line
data/processed/sku_lines.csv   3,064 matched line items (committed, so the build runs without the raw files)
data/inputs/                   stock on hand, PO receipts, landed-cost assumptions
output/                        generated workbook, CSVs and summary
tests/                         unit tests and an end-to-end regression test
```
