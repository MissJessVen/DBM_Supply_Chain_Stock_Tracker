# Data

## raw/ (not committed)

The 19 quarterly PhilGEPS extracts of DepEd procurement, one CSV per quarter, named like
`2024_Q4_PHILGEPS_DEPED.csv`. The quarter is read from the `YYYY_QN` part of the file name.
Together they are about 160 MB, so they are not in the repository. Put them here to run
`python -m stock_tracker extract`.

Files used: 2021-Q1 to 2025-Q4, except 2022-Q1 (not available).

## processed/sku_lines.csv (committed)

One row per PhilGEPS line item matched to a tracked SKU (3,064 rows), with the fields the tracker needs:
quarter, buying office, tender published date, item, quantity, unit of measure, approved budget, and, where the
line was awarded, the award reference, dates, contract amount and supplier. Amounts ending in
`_php_thousands` are in thousands of pesos, as in the source.

## inputs/ (edit these)

- `stock_on_hand.csv`: stock on hand per SKU. A scenario: PhilGEPS has no inventory data.
- `po_receipts.csv`: goods receipts against PO references (`po_ref`, `received_qty`, `received_date`).
- `landed_cost_assumptions.csv`: freight & insurance, duty, brokerage and inland rates per importable SKU,
  plus an optional supplier quote in USD. Placeholders: replace with real quotes and HS-code duty rates.
