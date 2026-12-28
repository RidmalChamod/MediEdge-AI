"""Score a next-site predictor against the site-change labels (Phase 3 task 2, #75).

Reads a predictions CSV (one row per trip second: trip_id, t_trip_s, pred_site, pred_in_s [, prob]
[, pred_edge, pred_edge_in_s]; see src/mediedge/scoring.py) and the labels of make_site_labels.py (data.md §9), and
prints the scores for the next site and the next edge server, in total and per group. Any layout: sites, edges,
seeds and trips come from the files.

Output: results/scores/<predictions name>.csv (git-ignored), one row per level and group.

Usage:
  python scripts/sim/score_predictions.py --pred results/predictions/road_graph.csv
  python scripts/sim/score_predictions.py --pred P.csv --moves all                  # every site change (as EXP-005)
  python scripts/sim/score_predictions.py --pred P.csv --labels data/processed/site_labels_a3.csv
  python scripts/sim/score_predictions.py --pred P.csv --edge-map E.csv --by traffic seed
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from mediedge.scoring import load_edge_map, load_labels, prepare, score_by, truth_table  # noqa: E402

LABELS = ROOT / "data" / "processed" / "site_labels.csv"
OUT_DIR = ROOT / "results" / "scores"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--pred", type=Path, required=True, help="predictions CSV")
    p.add_argument("--labels", type=Path, default=LABELS, help="site_labels*.csv (default: %(default)s)")
    p.add_argument("--trips", type=Path, help="site_labels_trips*.csv (default: next to --labels)")
    p.add_argument("--moves", choices=["real", "all"], default="real",
                   help="real: real moves only, the answer key (default); all: every site change")
    p.add_argument("--edge-map", type=Path, help="CSV site_id,edge_id (default: one edge server per site)")
    p.add_argument("--horizon", type=float, default=60.0, help="seconds ahead that count (default: %(default)s)")
    p.add_argument("--lead", type=float, default=15.0,
                   help="warning needed to prepare in time, s (default: %(default)s; prep time from decision 0007)")
    p.add_argument("--min-prob", type=float, default=0.0, help="ignore predictions with prob below this")
    p.add_argument("--by", nargs="*", default=["traffic"], help="group columns (default: traffic)")
    p.add_argument("--out", type=Path, help="output CSV (default: results/scores/<pred name>.csv)")
    a = p.parse_args()

    for f in (a.pred, a.labels):
        if not f.exists():
            sys.exit(f"[stop] {f} not found")
    labels, trips = load_labels(a.labels, a.trips)
    edge_map = load_edge_map(a.edge_map)
    truth = truth_table(labels, trips, a.moves, edge_map)
    df = prepare(pd.read_csv(a.pred), truth, edge_map, a.min_prob)
    res = score_by(df, a.by, a.horizon, a.lead)

    out = a.out or OUT_DIR / f"{a.pred.stem}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    res.to_csv(out, index=False)

    n_trips = df.trip_id.nunique()
    print(f"{a.pred.name}: {n_trips} trips, {len(df)} seconds; truth {a.labels.name} ({a.moves} moves), "
          f"{df.cur_site.nunique()} sites on {df.cur_edge.nunique()} edge servers; horizon {a.horizon:g} s")
    show = res.copy()
    for c in show.columns:
        if c in ("seen", "right", "false_alarm", "missed") or c.startswith("lead_ge"):
            show[c] = (show[c] * 100).round(1).astype(str) + " %"
        elif c.endswith("_s"):
            show[c] = show[c].round(1)
    print(show.drop(columns="rows").to_string(index=False))
    print(f"[ok] {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}")


if __name__ == "__main__":
    main()
