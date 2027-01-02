"""B4b: the road graph (B4) with "no quick return", holding out whole seeds (decision 0018; Phase 3 task 7, #79).

B4 often predicts the edge server the ambulance has only just left (EXP-011: 91 % of its waste). B4b drops a
prediction of the edge server left at most w seconds ago (src/mediedge/baselines.py: last_left, no_quick_return).
"Left" comes from the live A3 serving site, short visits included, so only the past is used.

For each seed, w is picked from configs/baselines.json no_return_windows_s by the f1 of 0017 preparations on the other
seeds (as B3's window and the HMM's values), then applied to the held-out seed. w = 0 keeps B4 as it is.

Run it on B4 (road_graph<tag>_a3.csv, predict_road_graph.py) and on the road graph with a wrong route
(road_next_wrong_road<tag>_a3.csv, predict_hmm.py) for the wrong-route check of EXP-007.

Output (git-ignored), in the scoring tool's format plus test_seed and no_return_s:
  results/predictions/<out>  (default: b4b<tag>_a3.csv)

Usage:
  python scripts/sim/predict_b4b.py                                    # 1732 m
  python scripts/sim/predict_b4b.py --tag _isd800 --traces data/processed/traces_isd800 --a3 data/processed/a3_isd800 \
      --labels data/processed/site_labels_isd800_a3.csv --edge-map data/processed/edge_groups_isd800.csv
  python scripts/sim/predict_b4b.py --tag _isd800 ... --pred results/predictions/road_next_wrong_road_isd800_a3.csv \
      --out b4b_wrong_road_isd800_a3.csv
  python scripts/sim/predict_b4b.py --window 10 --traces data/processed/traces_isd800_offroute ...   # fixed w, no tuning
--window: one fixed w for all trips, e.g. for the detours and hospital changes (#111), with the w the normal trips chose.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from mediedge import a3  # noqa: E402
from mediedge import baselines as bl  # noqa: E402
from mediedge.preparations import f1, preparations  # noqa: E402
from mediedge.scoring import edge_of, load_edge_map, load_labels, prepare, seed_folds, truth_table  # noqa: E402

PRED_DIR = ROOT / "results" / "predictions"
A3_DIR = ROOT / "data" / "processed" / "a3"


def left_table(traces: Path, a3_dir: Path, edge_map: dict) -> pd.DataFrame:
    """trip_id, t_trip_s, left_edge, since_s: per second, the edge server left at the latest live edge change."""
    files = sorted(traces.glob("trace_*.csv"))
    if not files:
        sys.exit(f"[stop] no trace_*.csv in {traces}")
    tr = pd.concat([pd.read_csv(f, usecols=["trip_id", "time_s", "t_trip_s"]) for f in files], ignore_index=True)
    f = a3_dir / "a3_serving.csv"
    if not f.is_file():
        sys.exit(f"[stop] no {f}: run scripts/sim/make_a3_handovers.py first")
    srv = pd.read_csv(f, usecols=["trip_id", "time_s", "a3_serving_site"], keep_default_na=False)
    d = tr.merge(srv, on=["trip_id", "time_s"], how="left", validate="one_to_one")
    if d.a3_serving_site.isna().any():
        sys.exit("[stop] A3 output does not cover every trace row (other traces or an old A3 run?)")
    d["t_trip_s"] = d.t_trip_s.round().astype(int)
    d = d.sort_values(["trip_id", "t_trip_s"])
    out = []
    for tid, g in d.groupby("trip_id", sort=False):
        left, since = bl.last_left([edge_of(s, edge_map) for s in g.a3_serving_site], g.t_trip_s)
        out.append(pd.DataFrame({"trip_id": tid, "t_trip_s": g.t_trip_s.to_numpy(), "left_edge": left,
                                 "since_s": since}))
    return pd.concat(out, ignore_index=True)


def apply(pred: pd.DataFrame, window_s: float) -> pd.DataFrame:
    """pred with left_edge / since_s / pred_edge columns -> B4b predictions for one window."""
    keep = bl.no_quick_return(pred.pred_edge, pred.left_edge, pred.since_s, window_s)
    out = pred.copy()
    out["pred_site"] = out.pred_site.astype(object).where(keep, None)
    out["pred_in_s"] = out.pred_in_s.where(keep, np.nan)
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--pred", type=Path, help="B4 predictions (default: results/predictions/road_graph<tag>_a3.csv)")
    p.add_argument("--traces", type=Path, default=a3.TRACES_DIR, help="folder of trace_*.csv")
    p.add_argument("--a3", type=Path, default=A3_DIR, help="folder with a3_serving.csv")
    p.add_argument("--labels", type=Path, default=ROOT / "data" / "processed" / "site_labels_a3.csv")
    p.add_argument("--edge-map", type=Path, help="CSV site_id,edge_id (default: one edge server per site)")
    p.add_argument("--config", type=Path, default=bl.CONFIG_FILE)
    p.add_argument("--tag", default="", help="layout suffix, e.g. _isd800")
    p.add_argument("--out", help="output file name in results/predictions (default: b4b<tag>_a3.csv)")
    p.add_argument("--window", type=float, help="fixed w for all trips instead of tuning per seed")
    a = p.parse_args()

    pred_file = a.pred or PRED_DIR / f"road_graph{a.tag}_a3.csv"
    if not pred_file.is_file() or not a.labels.is_file():
        sys.exit(f"[stop] need {pred_file} and {a.labels}")
    windows = bl.load_config(a.config)["no_return_windows_s"]
    edge_map = load_edge_map(a.edge_map)
    labels, trips = load_labels(a.labels)
    truth = truth_table(labels, trips, edge_map=edge_map)

    pred = pd.read_csv(pred_file, dtype={"pred_site": str})
    pred = pred[[c for c in pred.columns if c in ("trip_id", "t_trip_s", "pred_site", "pred_in_s")]].copy()
    pred["t_trip_s"] = pred.t_trip_s.round().astype(int)
    pred = pred.merge(left_table(a.traces, a.a3, edge_map), on=["trip_id", "t_trip_s"], how="left",
                      validate="one_to_one")
    pred["since_s"] = pred.since_s.fillna(np.inf)
    pred["pred_edge"] = [edge_of(s, edge_map) for s in pred.pred_site]

    cols = ["trip_id", "t_trip_s", "pred_site", "pred_in_s"]
    out = []
    if a.window is not None:
        out.append(apply(pred, a.window)[cols].assign(test_seed="fixed", no_return_s=a.window))
        print(f"  no return within {a.window:g} s (fixed), all trips")
    for seed, train, test in ([] if a.window is not None else seed_folds(trips)):
        tr = pred[pred.trip_id.isin(train)]
        score = {w: f1(*preparations(prepare(apply(tr, w)[cols], truth, edge_map))) for w in windows}
        best = max(windows, key=lambda w: (score[w], -w))           # a tie: the shorter window
        out.append(apply(pred[pred.trip_id.isin(test)], best)[cols].assign(test_seed=seed, no_return_s=best))
        print(f"  seed {seed} held out: no return within {best:g} s (f1 {score[best]:.3f}; "
              f"plain B4 {score[0] if 0 in score else float('nan'):.3f})")
    res = pd.concat(out, ignore_index=True)
    f = PRED_DIR / (a.out or f"b4b{a.tag}_a3.csv")
    f.parent.mkdir(parents=True, exist_ok=True)
    res.to_csv(f, index=False)
    print(f"[ok] {f.relative_to(ROOT)}: {res.trip_id.nunique()} trips, {len(res)} rows, from {pred_file.name}")


if __name__ == "__main__":
    main()
