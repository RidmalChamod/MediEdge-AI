"""One table with the scores of the baselines B0-B4 and perfect prediction (decision 0017; #67, #78).

Reads the predictions of predict_baselines.py (B0-B3) and predict_road_graph.py --source a3 (B4) and scores each on
the same trips and labels:
- the five metrics of 0017 on migrations (src/mediedge/preparations.py), and
- the scoring tool's numbers (src/mediedge/scoring.py, task 2) for the next site and the next edge server.
"Perfect" knows the labels: the best possible score, not a baseline. More predictors (e.g. the HMM): --pred.

Output (git-ignored): results/scores/baselines<tag>[_a3].csv (0017 metrics; in total, per traffic level, and for
migrations to the hospital's edge server if the layout has one) and ..._tool.csv (scoring tool).

Usage:
  python scripts/sim/score_baselines.py
  python scripts/sim/score_baselines.py --tag _isd800 --labels data/processed/site_labels_isd800_a3.csv \
      --edge-map data/processed/edge_groups_isd800.csv
  python scripts/sim/score_baselines.py --only-pred --tag _isd800_offroute --labels L.csv --edge-map E.csv --pred P1.csv P2.csv
--only-pred: score only the --pred files (and Perfect), e.g. for trips without B0-B4 files (detours, #111).
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from mediedge.preparations import PREP_TIMES_S, preparations, summary  # noqa: E402
from mediedge.scoring import load_edge_map, load_labels, prepare, score_by, truth_table  # noqa: E402

PRED_DIR = ROOT / "results" / "predictions"
OUT_DIR = ROOT / "results" / "scores"
METHODS = {"B0 A3 only": "b0_a3_only", "B1 nearest tower": "b1_nearest_tower",
           "B2 strongest signal": "b2_strongest_signal", "B3 A3 trend": "b3_a3_trend", "B4 road graph": "road_graph"}


def metric_rows(name: str, df: pd.DataFrame, prep_times, switch_s: float, hospital: str) -> list[dict]:
    preps, migs = preparations(df)
    trips = df.drop_duplicates("trip_id")
    rows = [{"method": name, "group": "all", **summary(preps, migs, len(trips), prep_times, switch_s)}]
    for lvl, g in trips.groupby("traffic"):
        rows.append({"method": name, "group": lvl, **summary(preps[preps.traffic == lvl], migs[migs.traffic == lvl],
                                                             len(g), prep_times, switch_s)})
    if (migs.to == hospital).any():
        rows.append({"method": name, "group": f"to {hospital}",
                     **summary(preps[preps.edge == hospital], migs[migs.to == hospital], len(trips), prep_times,
                               switch_s)})
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--source", choices=["a3", "simu5g"], default="a3")
    p.add_argument("--labels", type=Path, help="site_labels*.csv (default: the source's 1732 m labels)")
    p.add_argument("--edge-map", type=Path, help="CSV site_id,edge_id (default: one edge server per site)")
    p.add_argument("--tag", default="", help="layout suffix of the predictions and the output, e.g. _isd800")
    p.add_argument("--pred", type=Path, nargs="*", default=[], help="more prediction files to add to the table")
    p.add_argument("--prep", type=float, nargs="+", default=PREP_TIMES_S, help="preparation times, s (test values)")
    p.add_argument("--switch", type=float, default=0.0, help="switch time per migration, s (not measured yet, 0007)")
    p.add_argument("--hospital-edge", default="E-H")
    p.add_argument("--only-pred", action="store_true", help="score only the --pred files, not B0-B4")
    a = p.parse_args()

    suffix = a.tag + ("_a3" if a.source == "a3" else "")
    labels_file = a.labels or ROOT / "data" / "processed" / f"site_labels{'_a3' if a.source == 'a3' else ''}.csv"
    files = ({} if a.only_pred else {m: PRED_DIR / f"{f}{suffix}.csv" for m, f in METHODS.items()}) | {f.stem: f for f in a.pred}
    missing = [str(f) for f in [labels_file, *files.values()] if not f.is_file()]
    if missing:
        sys.exit("[stop] not found: " + ", ".join(missing)
                 + "\n       run predict_baselines.py and predict_road_graph.py (same --source) first")
    edge_map = load_edge_map(a.edge_map)
    truth = truth_table(*load_labels(labels_file), edge_map=edge_map)
    preds = {m: pd.read_csv(f) for m, f in files.items()}
    preds["Perfect"] = truth[["trip_id", "t_trip_s"]].assign(
        pred_site=truth.next_site, pred_in_s=truth.next_in_s, pred_edge=truth.next_edge,
        pred_edge_in_s=truth.next_edge_in_s)

    metrics, tool, n_trips = [], [], truth.trip_id.nunique()
    for name, pred in preds.items():
        if pred.trip_id.nunique() != n_trips:                      # 0017: the same trips for every method
            sys.exit(f"[stop] {name}: {pred.trip_id.nunique()} trips, the labels have {n_trips}")
        df = prepare(pred, truth, edge_map)
        metrics += metric_rows(name, df, a.prep, a.switch, a.hospital_edge)
        tool.append(score_by(df, ["traffic"]).assign(method=name))
    metrics, tool = pd.DataFrame(metrics), pd.concat(tool, ignore_index=True)
    tool.insert(0, "method", tool.pop("method"))

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / f"baselines{suffix}.csv"
    metrics.to_csv(out, index=False)
    tool.to_csv(out.with_name(f"{out.stem}_tool.csv"), index=False)

    def show(d, shares):
        d = d.copy()
        for c in d.columns:
            if c in shares or c.startswith("lead_ge"):
                d[c] = [("-" if pd.isna(x) else f"{x:.1%}") for x in d[c]]
        return d.round(2).to_string(index=False)
    print(f"{labels_file.name}: {n_trips} trips. Interruption = seconds per trip, switch time {a.switch:g} s")
    print(show(metrics, {"wasted", "accuracy", "missed"}))
    print("\nScoring tool, all trips (time error of B1 and B2: no meaning, they give no time)")
    print(show(tool[tool.group == "all"].drop(columns=["group", "rows"]), {"seen", "right", "false_alarm", "missed"}))
    print(f"[ok] {out.relative_to(ROOT)}, {out.stem}_tool.csv")


if __name__ == "__main__":
    main()
