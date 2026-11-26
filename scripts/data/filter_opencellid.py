"""Filter an OpenCelliD country export to a study-area bounding box.

The study area is not built in: pass it with --bbox.

Usage
  python scripts/data/filter_opencellid.py <export.csv.gz> --name <area-name> --bbox NORTH SOUTH EAST WEST

Output
  data/processed/opencellid_<name>.csv
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import _bootstrap  # noqa: E402,F401
from mediedge.config import DATA_PROCESSED  # noqa: E402

COLUMNS = ["radio", "mcc", "net", "area", "cell", "unit", "lon", "lat", "range",
           "samples", "changeable", "created", "updated", "averageSignal"]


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
    ap.add_argument("export", type=Path, help="OpenCelliD country export (.csv.gz or .csv)")
    ap.add_argument("--name", required=True, help="short name for the area, used in the output file name")
    ap.add_argument("--bbox", required=True, nargs=4, type=float,
                    metavar=("NORTH", "SOUTH", "EAST", "WEST"), help="bounding box in WGS84 degrees")
    args = ap.parse_args()

    north, south, east, west = args.bbox
    df = read_export(args.export)
    area = df[df.lat.between(south, north) & df.lon.between(west, east)]
    area = area.sort_values(["radio", "net", "samples"], ascending=[True, True, False])

    out = DATA_PROCESSED / f"opencellid_{args.name}.csv"
    DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    area.to_csv(out, index=False)

    print(f"Export rows: {len(df):,}   Rows in bbox: {len(area):,}")
    print(f"saved {out}\n")
    print("By radio type:\n" + area.radio.value_counts().to_string() + "\n")
    print("By operator (MNC) and radio:\n" + area.groupby(["net", "radio"]).size().unstack(fill_value=0).to_string())
    if len(area):
        print(f"\nLast updated range: {area.updated.min():%Y-%m-%d} .. {area.updated.max():%Y-%m-%d}")
    print("\n-> record these numbers in docs/04-data/02-opencellid.md")


if __name__ == "__main__":
    main()
