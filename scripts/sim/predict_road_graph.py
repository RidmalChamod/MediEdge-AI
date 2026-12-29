"""Road graph next-site predictions, holding out whole seeds (Phase 3 task 2 check, #75; baseline for task 5a).

For each seed: learn the road -> site map from the other seeds (make_road_cells.fit, every traffic level of the
held-out seed left out), then from every second of the held-out trips follow the route with
RoadGraph.next_site_change() (EXP-005). Writes one prediction row per trip second in the scoring tool's format
(src/mediedge/scoring.py):

    trip_id, t_trip_s, pred_site, pred_in_s, test_seed

The current site and the road -> site map use the same handover source as the labels it is scored on
(data.md §11): --source simu5g (default) = the trace's serving site; --source a3 = A3's serving site from
<a3 folder>/a3_serving.csv (make_a3_handovers.py), joined on trip_id + time_s as make_site_labels.py does. Scoring
a Simu5G-based prediction on the A3 labels misses almost every move: Simu5G switches about 5 s earlier, so the
prediction disappears just before the A3 change.

Road speeds: by default data/processed/road_speeds.csv, learned on all trips (as in EXP-005), so only the road -> site
map is held out. --holdout-speeds learns the speeds on the training seeds too: use it for new layouts.

Usage:
  python scripts/sim/predict_road_graph.py                       # -> results/predictions/road_graph.csv
  python scripts/sim/predict_road_graph.py --source a3        # -> results/predictions/road_graph_a3.csv
  python scripts/sim/predict_road_graph.py --source a3 --traces data/processed/traces_isd800 \
      --a3 data/processed/a3_isd800 --holdout-speeds --out results/predictions/road_graph_isd800_a3.csv
then
  python scripts/sim/score_predictions.py --pred results/predictions/road_graph.csv --moves all   # EXP-005 check
  python scripts/sim/score_predictions.py --pred results/predictions/road_graph_a3.csv --labels data/processed/site_labels_a3.csv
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
from mediedge.road_graph import SPEEDS_FILE, RoadGraph  # noqa: E402
from mediedge.scoring import seed_folds  # noqa: E402

HORIZON_S = 120.0      # look this far ahead along the route (EXP-005: 2 x 60 s)
A3_DIR = ROOT / "data" / "processed" / "a3"


def use_a3(df: pd.DataFrame, a3_dir: Path) -> pd.DataFrame:
    """Replace the Simu5G serving cell and site with A3's (a3_serving.csv), every trace row."""
    f = a3_dir / "a3_serving.csv"
    if not f.is_file():
        sys.exit(f"[stop] no {f}: run scripts/sim/make_a3_handovers.py first (A3 values in configs/a3.json)")
    a3 = pd.read_csv(f, usecols=["trip_id", "time_s", "a3_serving_cell", "a3_serving_site"], keep_default_na=False)
    out = df.drop(columns=["serving_cell", "serving_site"]).merge(
        a3.rename(columns={"a3_serving_cell": "serving_cell", "a3_serving_site": "serving_site"}),
        on=["trip_id", "time_s"], how="left", validate="one_to_one")
    if out.serving_site.isna().any() or (out.serving_site == "").any():
        sys.exit("[stop] A3 output does not cover every trace row (other traces or an old A3 run?)")
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--traces", type=Path, default=make_road_speeds.TRACES, help="folder of trace_*.csv")
    p.add_argument("--source", choices=["simu5g", "a3"], default="simu5g",
                   help="handover source of the current site and the road -> site map; must match the labels")
    p.add_argument("--a3", type=Path, default=A3_DIR, help="folder with a3_serving.csv (--source a3)")
    p.add_argument("--speeds", type=Path, default=SPEEDS_FILE, help="road speeds file (not with --holdout-speeds)")
    p.add_argument("--holdout-speeds", action="store_true", help="learn the road speeds on the training seeds only")
    p.add_argument("--out", type=Path, help="default: results/predictions/road_graph[_a3].csv")
    p.add_argument("--horizon", type=float, default=HORIZON_S, help="seconds ahead (default: %(default)s)")
    a = p.parse_args()

    files = sorted(a.traces.glob("trace_*.csv"))
    if not files:
        sys.exit(f"[stop] no trace_*.csv in {a.traces}")
    if not a.holdout_speeds and not a.speeds.is_file():
        sys.exit(f"[stop] {a.speeds} not found: run make_road_speeds.py first")
    g0 = RoadGraph(cells_file=None)
    df = make_road_speeds.load(g0, a.traces)                        # edge and position along it, per trace row
    df = df.join(pd.concat([pd.read_csv(f, usecols=["t_trip_s", "serving_cell", "serving_site"]) for f in files],
                           ignore_index=True))
    if a.source == "a3":
        df = use_a3(df, a.a3)
    out_file = a.out or ROOT / "results" / "predictions" / f"road_graph{'_a3' if a.source == 'a3' else ''}.csv"

    out = []
    trips = df.drop_duplicates("trip_id")[["trip_id", "seed"]]
    for seed, train, test in seed_folds(trips):
        d = df[df.trip_id.isin(train)]
        speeds = None
        if a.holdout_speeds:
            sp = make_road_speeds.fit(g0, d)
            speeds = dict(zip(sp.road_id, sp.speed_mps))
        g = RoadGraph(speeds_file=None if a.holdout_speeds else a.speeds, speeds=speeds, cells_file=None,
                      cells=fit(g0, d))
        t = df[df.trip_id.isin(test)]
        pred = [g.next_site_change(e, pos, s, horizon_s=a.horizon) for e, pos, s in zip(t.edge, t.pos_m, t.serving_site)]
        out.append(pd.DataFrame({"trip_id": t.trip_id.to_numpy(), "t_trip_s": t.t_trip_s.round().astype(int),
                                 "pred_site": [x[2] if x else None for x in pred],
                                 "pred_in_s": [x[0] if x else np.nan for x in pred], "test_seed": seed}))
        print(f"  seed {seed}: trained on {len(train)} trips, predicted {len(test)} trips")
    res = pd.concat(out, ignore_index=True)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    res.to_csv(out_file, index=False)
    print(f"[ok] {len(res)} rows ({a.source} serving site) -> {out_file}")


if __name__ == "__main__":
    main()
