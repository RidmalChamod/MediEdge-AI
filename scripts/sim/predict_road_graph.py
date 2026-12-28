"""Road graph next-site predictions, holding out whole seeds (Phase 3 task 2 check, #75; baseline for task 5a).

For each seed: learn the road -> site map from the other seeds (make_road_cells.fit, every traffic level of the
held-out seed left out), then from every second of the held-out trips follow the route with
RoadGraph.next_site_change() (EXP-005). Writes one prediction row per trip second in the scoring tool's format
(src/mediedge/scoring.py):

    trip_id, t_trip_s, pred_site, pred_in_s, test_seed

The current site is the trace's serving site. Road speeds come from data/processed/road_speeds.csv, learned on all
trips (as in EXP-005); only the road -> site map is held out.

Usage:
  python scripts/sim/predict_road_graph.py                       # -> results/predictions/road_graph.csv
  python scripts/sim/predict_road_graph.py --traces data/processed/traces_isd800 --out results/predictions/road_graph_isd800.csv
then
  python scripts/sim/score_predictions.py --pred results/predictions/road_graph.csv --moves all   # EXP-005 check
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts" / "sim"))
import make_road_speeds  # noqa: E402
from make_road_cells import fit  # noqa: E402
from mediedge.road_graph import RoadGraph  # noqa: E402
from mediedge.scoring import seed_folds  # noqa: E402

HORIZON_S = 120.0      # look this far ahead along the route (EXP-005: 2 x 60 s)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--traces", type=Path, default=make_road_speeds.TRACES, help="folder of trace_*.csv")
    p.add_argument("--out", type=Path, default=ROOT / "results" / "predictions" / "road_graph.csv")
    p.add_argument("--horizon", type=float, default=HORIZON_S, help="seconds ahead (default: %(default)s)")
    a = p.parse_args()

    files = sorted(a.traces.glob("trace_*.csv"))
    if not files:
        sys.exit(f"[stop] no trace_*.csv in {a.traces}")
    make_road_speeds.TRACES = a.traces                    # load() reads this folder
    g0 = RoadGraph(cells_file=None)
    df = make_road_speeds.load(g0)                        # edge and position along it, per trace row
    df = df.join(pd.concat([pd.read_csv(f, usecols=["t_trip_s", "serving_cell", "serving_site"]) for f in files],
                           ignore_index=True))

    out = []
    trips = df.drop_duplicates("trip_id")[["trip_id", "seed"]]
    for seed, train, test in seed_folds(trips):
        g = RoadGraph(cells_file=None, cells=fit(g0, df[df.trip_id.isin(train)]))
        t = df[df.trip_id.isin(test)]
        pred = [g.next_site_change(e, pos, s, horizon_s=a.horizon) for e, pos, s in zip(t.edge, t.pos_m, t.serving_site)]
        out.append(pd.DataFrame({"trip_id": t.trip_id.to_numpy(), "t_trip_s": t.t_trip_s.round().astype(int),
                                 "pred_site": [x[2] if x else None for x in pred],
                                 "pred_in_s": [x[0] if x else np.nan for x in pred], "test_seed": seed}))
        print(f"  seed {seed}: trained on {len(train)} trips, predicted {len(test)} trips")
    res = pd.concat(out, ignore_index=True)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    res.to_csv(a.out, index=False)
    print(f"[ok] {len(res)} rows -> {a.out}")


if __name__ == "__main__":
    main()
