"""EXP-006: A3 handovers compared with Simu5G's, for several A3 values (Phase 2 task 3, #65).

Replays A3 (src/mediedge/a3.py, task 2) on the task 4 traces for each candidate value set, builds the site-change
labels with the same rules as make_site_labels.py (task 4), and compares with Simu5G's own handovers in the same
traces. The A3 values are not chosen yet (configs/a3.json is empty until the design session, #63), so every
candidate is shown; the table is the evidence for that choice.

Per value set and traffic level (offpeak / peak / all):
  handovers, site changes, ping-pong handovers          as in EXP-004 (ping-pong: back to the previous cell in 10 s)
  real moves, per trip, trips without a real move       site visits under 10 s ignored (data.md §9)
  same cell as Simu5G                                   share of trace seconds with the same serving cell
  matched real moves, A3 later by                       real moves with the same from/to site in the same trip
                                                        as Simu5G (nearest in time), and the median time difference
                                                        A3 - Simu5G in seconds (> 0: A3 moves later)

Output: printed tables and results/exp006/a3_vs_simu5g.csv (results/ is not in git).

Usage:
  python scripts/sim/compare_a3_simu5g.py                        # default candidates
  python scripts/sim/compare_a3_simu5g.py --sets 3:1 3:2 4:1     # hysteresis_db:ttt_s (offset 0)
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts" / "sim"))
from make_site_labels import TRACES, build, edge_servers, from_a3, load_simu5g  # noqa: E402
from mediedge.a3 import CELLS_FILE, A3Config, load_cells, replay_trace  # noqa: E402

DEFAULT_SETS = ["0:0", "1:1", "2:0", "2:1", "3:0", "3:1", "3:2", "4:1", "5:1"]   # hysteresis_db:ttt_s, offset 0
PING_PONG_S = 10.0     # same window as the traces (EXP-004) and the labels
OUT = ROOT / "results" / "exp006" / "a3_vs_simu5g.csv"


def matched_delay(a3_lab: pd.DataFrame, s5_lab: pd.DataFrame) -> tuple[int, int, float]:
    """(A3 real moves, matched to a Simu5G real move with the same trip and sites, median A3 - Simu5G seconds)."""
    a, s = a3_lab[a3_lab.real == 1], s5_lab[s5_lab.real == 1]
    diffs = []
    for r in a.itertuples():
        cand = s[(s.trip_id == r.trip_id) & (s.real_from == r.real_from) & (s.to_site == r.to_site)]
        if len(cand):
            d = r.t_trip_s - cand.t_trip_s.to_numpy()
            diffs.append(d[np.argmin(np.abs(d))])
    return len(a), len(diffs), float(np.median(diffs)) if diffs else float("nan")


def row(name: str, lab: pd.DataFrame, trips: pd.DataFrame, ho: int, pp: int, same: float,
        s5_lab: pd.DataFrame | None) -> dict:
    n = len(trips)
    out = {"rule": name, "trips": n, "handovers": ho, "site_changes": len(lab), "ping_pong_handovers": pp,
           "real_moves": int(lab.real.sum()), "real_per_trip": round(lab.real.sum() / n, 2),
           "trips_no_real_move": int((trips.real_moves == 0).sum()), "same_cell_as_simu5g": round(same, 3)}
    if s5_lab is not None:
        _, m, d = matched_delay(lab, s5_lab)
        out.update(matched_real_moves=m, a3_later_by_s=d)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sets", nargs="+", default=DEFAULT_SETS, help="hysteresis_db:ttt_s pairs (offset 0)")
    ap.add_argument("--traces", type=Path, default=TRACES)
    ap.add_argument("--cells", type=Path, default=CELLS_FILE)
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()

    files = sorted(args.traces.glob("trace_*.csv"))
    if not files:
        sys.exit(f"no traces in {args.traces}")
    raw = pd.concat([pd.read_csv(p) for p in files], ignore_index=True)
    cells = load_cells(args.cells)
    base = load_simu5g(args.traces)
    edge = edge_servers(set(base.serving_site))
    s5_lab, s5_trips = build(base, edge, "simu5g")

    rows = []
    for lvl in ["offpeak", "peak", "all"]:
        sel = (lambda d: d) if lvl == "all" else (lambda d, lvl=lvl: d[d.traffic == lvl])
        r = sel(raw)
        rows.append({"traffic": lvl, **row("Simu5G", sel(s5_lab), sel(s5_trips), int(r.handover.sum()),
                                           int(r.ping_pong.sum()), 1.0, None)})
    for spec in args.sets:
        h, ttt = spec.split(":")
        cfg = A3Config(float(h), 0.0, int(ttt), PING_PONG_S)
        out = replay_trace(raw, cfg, cells)
        a3 = out[["trip_id", "time_s", "a3_serving_site", "a3_ping_pong"]]
        lab, trips = build(from_a3(base, a3), edge, "a3")
        name = f"A3 {cfg.hysteresis_db:g} dB / {cfg.ttt_s} s"
        for lvl in ["offpeak", "peak", "all"]:
            o = out if lvl == "all" else out[out.traffic == lvl]
            pick = (lambda d: d) if lvl == "all" else (lambda d, lvl=lvl: d[d.traffic == lvl])
            rows.append({"traffic": lvl, **row(name, pick(lab), pick(trips), int(o.a3_handover.sum()),
                                               int(o.a3_ping_pong.sum()),
                                               float((o.a3_serving_cell == o.serving_cell).mean()), pick(s5_lab))})
        print(f"done {name}")

    res = pd.DataFrame(rows)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    res.to_csv(args.out, index=False)
    with pd.option_context("display.width", 200, "display.max_columns", 20):
        for lvl in ["all", "offpeak", "peak"]:
            print(f"\n== {lvl}")
            print(res[res.traffic == lvl].drop(columns="traffic").to_string(index=False))
    print(f"\n[ok] {args.out}")


if __name__ == "__main__":
    main()
