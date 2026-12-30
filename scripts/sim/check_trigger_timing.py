"""When should a preparation start? Check for the Phase 5 timing trigger (#89, decision 0020).

Compares, on the held-out HMM predictions, "start at once" (as soon as the next edge server is predicted within 60 s)
with "wait": start when the predicted time to the next server is no more than preparation time + margin (the trigger in
src/mediedge/trigger.py, other values from configs/trigger.json). Metrics and preparation
rule of decision 0017 (the case "the AI stops when the new server is not ready"). Also prints how much earlier than
predicted the ambulance arrives, which is what the margin has to cover.

Needs results/predictions/hmm<tag>_a3.csv (scripts/sim/predict_hmm.py, docs/data.md §12).

Usage:
  python scripts/sim/check_trigger_timing.py --tag _isd800 --edge-map data/processed/edge_groups_isd800.csv
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from mediedge import trigger  # noqa: E402
from mediedge.preparations import HORIZON_S, MIN_PROB, PREP_TIMES_S, preparations  # noqa: E402
from mediedge.scoring import load_edge_map, load_labels, prepare, truth_table  # noqa: E402


def early_arrival(df: pd.DataFrame) -> pd.Series:
    """Predicted minus real seconds to the next edge server (> 0: the ambulance is earlier than predicted), where the
    right server is predicted within the horizon with enough probability. Index: the seed of the trip."""
    d = df[(df.prob >= MIN_PROB) & (df.pred_edge == df.next_edge) & (df.pred_edge_in_s <= HORIZON_S)]
    return pd.Series((d.pred_edge_in_s - d.next_edge_in_s).to_numpy(), index=d.seed)


def result(pred: pd.DataFrame, truth: pd.DataFrame, edge_map: dict, cfg: dict, prep_s: float) -> dict:
    """Scores when the trigger with the values cfg decides when a preparation starts."""
    p = pred.copy()
    p.loc[~trigger.start_now(p.pred_in_s, prep_s, cfg, p.prob), "pred_in_s"] = np.nan
    preps, migs = preparations(prepare(p, truth, edge_map))
    n = truth.trip_id.nunique()
    return {"prep_s": prep_s, "preparations": len(preps), "wasted": 1 - preps.used.mean(),
            "missed": 1 - migs.prepared.mean(), "late": (migs.prepared & (migs.lead_s < prep_s)).mean(),
            "interruption_s": np.maximum(0, prep_s - migs.lead_s).sum() / n,
            "idle_ready_s": np.maximum(0, migs.lead_s - prep_s).sum() / n}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tag", default="", help="layout suffix, e.g. _isd800")
    ap.add_argument("--edge-map", type=Path, help="CSV site_id,edge_id (default: one edge server per site)")
    ap.add_argument("--sure", type=float, default=0.95, help="how sure we must be to be ready in time (v3: 0.95)")
    ap.add_argument("--margins", type=float, nargs="+", default=[0, 5, 10, 15, 20], help="margins to compare, s")
    a = ap.parse_args()

    f = ROOT / "results" / "predictions" / f"hmm{a.tag}_a3.csv"
    if not f.is_file():
        sys.exit(f"[stop] {f} not found: run scripts/sim/predict_hmm.py first (docs/data.md section 12)")
    edge_map = load_edge_map(a.edge_map)
    truth = truth_table(*load_labels(ROOT / "data" / "processed" / f"site_labels{a.tag}_a3.csv"), edge_map=edge_map)
    pred = pd.read_csv(f, usecols=["trip_id", "t_trip_s", "pred_site", "pred_in_s", "prob"])

    err = early_arrival(prepare(pred, truth, edge_map))
    print(f"Earlier than predicted in {a.sure:.0%} of the seconds, by at most (learned without each seed): "
          + ", ".join(f"seed {s} {err[err.index != s].quantile(a.sure):.1f} s" for s in sorted(err.index.unique())))

    cfg = trigger.load_config()
    at_once = cfg | {"margin_s": cfg["horizon_s"]}
    rows = []
    for T in PREP_TIMES_S:
        rows.append({"rule": "start at once", **result(pred, truth, edge_map, at_once, T)})
        for m in a.margins:
            rows.append({"rule": f"margin {m:g} s", **result(pred, truth, edge_map, cfg | {"margin_s": m}, T)})
    out = pd.DataFrame(rows)
    f = ROOT / "results" / "scores" / f"trigger_timing{a.tag}.csv"
    f.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(f, index=False)
    for c in ("wasted", "missed", "late"):
        out[c] = (out[c] * 100).round(1).astype(str) + " %"
    print("Per trip: interruption_s = AI not running; idle_ready_s = new server ready but not needed yet")
    print(out.round(2).to_string(index=False))
    print(f"[ok] {f.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
