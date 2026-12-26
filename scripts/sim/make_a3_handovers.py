"""A3 handovers for all trips of the task 4 traces (Phase 2 task 2, #64). Uses src/mediedge/a3.py.

Reads data/processed/traces/trace_*.csv, the cell file (default data/processed/towers_uniform_isd1732.csv) and the
A3 values in configs/a3.json (stops while they are empty: decided in #63), replays A3 on every trip and writes:
  <out>/a3_serving.csv   one row per trace row: trip_id, time_s, a3_serving_cell, a3_serving_site, a3_handover,
                         a3_site_change, a3_ping_pong (join to the traces on trip_id + time_s)
  <out>/a3_events.csv    one row per A3 handover: trip_id, time_s, from_cell, to_cell, site_change, ping_pong
and prints totals next to Simu5G's handovers in the same traces.

Usage:
  python scripts/sim/make_a3_handovers.py                       # configs/a3.json -> data/processed/a3/
  python scripts/sim/make_a3_handovers.py --config other.json --out some/folder
  # another gNB layout (#68): its cell file (towers_*.csv or Simu5G *_cells.csv), its traces, its own output folder
  python scripts/sim/make_a3_handovers.py --cells data/processed/towers_<tag>.csv --traces <folder> --out data/processed/a3_<tag>
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from mediedge.a3 import CELLS_FILE, CONFIG_FILE, TRACES_DIR, events, load_cells, load_config, replay_trace  # noqa: E402

OUT_DIR = ROOT / "data" / "processed" / "a3"
A3_COLS = ["a3_serving_cell", "a3_serving_site", "a3_handover", "a3_site_change", "a3_ping_pong"]


def summary(df: pd.DataFrame, prefix: str) -> dict:
    per_trip = df.groupby("trip_id")[f"{prefix}site_change"].sum()
    return {"handovers": int(df[f"{prefix}handover"].sum()), "site changes": int(per_trip.sum()),
            "ping-pong handovers": int(df[f"{prefix}ping_pong"].sum()),
            "trips without site change": int((per_trip == 0).sum())}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", type=Path, default=CONFIG_FILE)
    ap.add_argument("--cells", type=Path, default=CELLS_FILE)
    ap.add_argument("--traces", type=Path, default=TRACES_DIR)
    ap.add_argument("--out", type=Path, default=OUT_DIR)
    args = ap.parse_args()

    try:
        cfg = load_config(args.config)
    except ValueError as e:
        raise SystemExit(f"[stop] {e}")
    try:
        cells = load_cells(args.cells)
    except FileNotFoundError as e:
        raise SystemExit(f"[stop] {e}")
    files = sorted(args.traces.glob("trace_*.csv"))
    if not files:
        raise SystemExit(f"[stop] no trace_*.csv in {args.traces}")
    df = pd.concat([pd.read_csv(p) for p in files], ignore_index=True)

    out = replay_trace(df, cfg, cells)
    ev = events(out)
    args.out.mkdir(parents=True, exist_ok=True)
    out[["trip_id", "time_s"] + A3_COLS].to_csv(args.out / "a3_serving.csv", index=False)
    ev.to_csv(args.out / "a3_events.csv", index=False)

    print(f"A3: hysteresis {cfg.hysteresis_db} dB + offset {cfg.offset_db} dB, time-to-trigger {cfg.ttt_s} s, "
          f"ping-pong window {cfg.ping_pong_s} s | {out.trip_id.nunique()} trips, {len(out)} rows, {len(cells)} cells")
    s5, a3 = summary(out, ""), summary(out, "a3_")
    print(f"{'':28}{'Simu5G':>8}{'A3':>8}")
    for k in s5:
        print(f"  {k:26}{s5[k]:>8}{a3[k]:>8}")
    print(f"  A3 serving cell = Simu5G serving cell in {(out.a3_serving_cell == out.serving_cell).mean():.1%} of rows")
    print(f"[ok] {args.out / 'a3_serving.csv'}, {args.out / 'a3_events.csv'} ({len(ev)} handovers)")


if __name__ == "__main__":
    main()
