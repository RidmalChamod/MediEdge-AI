"""Filter the OpenCelliD Sri Lanka export (MCC 413) to the Kandy study area.

Usage
  python scripts/data/filter_opencellid.py data/raw/opencellid/413.csv.gz

Output
  data/processed/opencellid_kandy.csv
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import _bootstrap  # noqa: E402,F401
from mediedge.config import DATA_PROCESSED, study_bbox  # noqa: E402

COLUMNS = ["radio", "mcc", "net", "area", "cell", "unit", "lon", "lat", "range",
           "samples", "changeable", "created", "updated", "averageSignal"]
OUT = DATA_PROCESSED / "opencellid_kandy.csv"


def read_export(path: Path) -> pd.DataFrame:
    # Country exports normally have no header row; the full-world file does. Handle both.
    head = pd.read_csv(path, nrows=1, header=None)
    has_header = str(head.iloc[0, 0]).strip().lower() == "radio"
    df = pd.read_csv(path, header=0 if has_header else None,
                     names=None if has_header else COLUMNS)
    for col in ("created", "updated"):
        df[col] = pd.to_datetime(df[col], unit="s", errors="coerce")
    return df


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("export", type=Path, help="path to 413.csv.gz (or .csv)")
    args = ap.parse_args()

    df = read_export(args.export)
    b = study_bbox()
    kandy = df[df.lat.between(b["south"], b["north"]) & df.lon.between(b["west"], b["east"])]
    kandy = kandy.sort_values(["radio", "net", "samples"], ascending=[True, True, False])

    DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    kandy.to_csv(OUT, index=False)

    print(f"Sri Lanka rows: {len(df):,}   Kandy box rows: {len(kandy):,}")
    print(f"saved {OUT}\n")
    print("By radio type:\n" + kandy.radio.value_counts().to_string() + "\n")
    print("By operator (MNC) and radio:\n" + kandy.groupby(["net", "radio"]).size().unstack(fill_value=0).to_string())
    if len(kandy):
        print(f"\nLast updated range: {kandy.updated.min():%Y-%m-%d} .. {kandy.updated.max():%Y-%m-%d}")
    print("\n-> record these numbers in docs/data/02-opencellid.md")


if __name__ == "__main__":
    main()
