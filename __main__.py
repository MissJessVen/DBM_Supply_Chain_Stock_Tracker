"""Command line:

    python -m stock_tracker build                 # processed data -> output/
    python -m stock_tracker extract --raw data/raw  # raw PhilGEPS CSVs -> data/processed/sku_lines.csv
    python -m stock_tracker build --service-level 0.98 --as-of 2025-09-30
"""
from __future__ import annotations

import argparse
from dataclasses import replace
from datetime import date
from pathlib import Path

from .config import Settings
from .pipeline import DEFAULT_INPUTS, DEFAULT_PROCESSED, ROOT, run


def _extract(args) -> None:
    from .clean import load_raw
    from .extract import match_skus, save_processed

    rows, stats = load_raw(args.raw)
    lines = match_skus(rows)
    out = Path(args.processed)
    out.parent.mkdir(parents=True, exist_ok=True)
    save_processed(lines, out)
    print(f"{stats['files']} files, {stats['rows_loaded']:,} rows loaded, {stats['rows_kept']:,} kept after removing "
          f"overlap; quarters without their own file: {', '.join(stats['quarters_without_file']) or 'none'}")
    print(f"{len(lines):,} line items matched to SKUs ({int(lines['awarded'].sum()):,} awarded) -> {out}")


def _build(args) -> None:
    from .report import markdown_summary, write_csvs, write_excel

    s = Settings()
    overrides = {k: v for k, v in {
        "as_of": date.fromisoformat(args.as_of) if args.as_of else None,
        "service_level": args.service_level, "target_cover_weeks": args.target_cover,
        "safety_stock_cap_weeks": args.ss_cap, "fx_php_per_usd": args.fx}.items() if v is not None}
    s = replace(s, **overrides)
    r = run(s, Path(args.processed), Path(args.inputs))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    write_excel(out / "stock_tracker.xlsx", r)
    write_csvs(out, r)
    md = markdown_summary(r)
    (out / "summary.md").write_text(md, encoding="utf-8")
    print(md)
    print(f"Wrote {out / 'stock_tracker.xlsx'} and CSVs to {out}/")


def main() -> None:
    p = argparse.ArgumentParser(prog="stock_tracker", description="Stock & procurement tracker on PhilGEPS DepEd data")
    sub = p.add_subparsers(dest="cmd")
    e = sub.add_parser("extract", help="clean raw quarterly CSVs and match line items to SKUs")
    e.add_argument("--raw", default=str(ROOT / "data" / "raw"))
    e.add_argument("--processed", default=str(DEFAULT_PROCESSED))
    b = sub.add_parser("build", help="build the tracker from processed data")
    b.add_argument("--processed", default=str(DEFAULT_PROCESSED))
    b.add_argument("--inputs", default=str(DEFAULT_INPUTS))
    b.add_argument("--out", default=str(ROOT / "output"))
    b.add_argument("--as-of")
    b.add_argument("--service-level", type=float)
    b.add_argument("--target-cover", type=float)
    b.add_argument("--ss-cap", type=float)
    b.add_argument("--fx", type=float)
    args = p.parse_args()
    if args.cmd == "extract":
        _extract(args)
    else:
        if args.cmd is None:
            args = b.parse_args([])
        _build(args)


if __name__ == "__main__":
    main()
