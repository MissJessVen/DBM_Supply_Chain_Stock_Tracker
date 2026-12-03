"""Load the quarterly PhilGEPS DepEd extracts and remove the overlap between files.

Each raw file is meant to hold one quarter, but some files also carry copies of
other quarters (every 2021 file repeats about 10,000 rows of 2024-Q4). So each
quarter is kept only from the file named for it; a quarter with no file of its
own keeps whatever rows turn up for it elsewhere.
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

NUMERIC = ["approved_budget_php_thousands", "quantity", "item_budget_php_thousands",
           "contract_amount_php_thousands", "contract_duration"]
DATES = ["procurement_reference_date", "published_date", "closing_date", "award_date",
         "award_published_date", "notice_to_proceed_date", "contract_effectivity_date",
         "contract_end_date"]
FILE_QUARTER = re.compile(r"(\d{4})_Q(\d)")


def file_quarter(path: Path) -> str:
    m = FILE_QUARTER.search(path.name)
    if not m:
        raise ValueError(f"Cannot tell the quarter from file name: {path.name}")
    return f"{m.group(1)}-Q{m.group(2)}"


def load_raw(raw_dir: str | Path) -> tuple[pd.DataFrame, dict]:
    """Read every quarterly CSV in raw_dir and return (clean rows, stats)."""
    files = sorted(Path(raw_dir).glob("*.csv"))
    if not files:
        raise FileNotFoundError(f"No CSV files in {raw_dir}")
    frames = []
    for f in files:
        d = pd.read_csv(f, dtype=str, low_memory=False)
        d["_file_quarter"] = file_quarter(f)
        frames.append(d)
    raw = pd.concat(frames, ignore_index=True)

    have_file = set(raw["_file_quarter"])
    keep = (raw["fiscal_quarter"] == raw["_file_quarter"]) | ~raw["fiscal_quarter"].isin(have_file)
    cols = [c for c in raw.columns if c != "_file_quarter"]
    df = raw[keep].drop_duplicates(subset=cols)[cols].copy()

    df = df.replace("NULL", pd.NA)
    for c in NUMERIC:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    for c in DATES:
        df[c] = pd.to_datetime(df[c], format="%m/%d/%Y", errors="coerce")
    df["awarded"] = df["contract_amount_php_thousands"].notna() & df["awardee_organization_name"].notna()

    stats = {"files": len(files), "rows_loaded": len(raw), "rows_kept": len(df),
             "quarters_without_file": sorted(set(df["fiscal_quarter"]) - have_file)}
    return df, stats
