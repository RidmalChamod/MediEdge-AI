"""Check the Phase 4 forecast columns against the real stays (#77; data.md §11 and §13).

The prediction files of predict_hmm.py (hmm, road_next) forecast, every second, the next edge server
(pred_next_edge), the stay there (stay_s, stay_open) and the server after it (after_edge), from what is known at that
second. The coverage table (make_coverage.py) has the real stays, known only after the trip. Scored on the seconds
where a real edge change comes within the horizon (60 s, as 0017):

- right next server:  pred_next_edge is the real next edge server
- stay error:         |stay_s - real dwell| where the next server is right, the real stay is between two moves and
                      the forecast is not open
- hospital stays:     where the real next stay is the trip's last, the share forecast as open (the route ends there)
- after right:        after_edge is the real server after the next one (right next server, real stay not the last)
- short:              stay_s under 15 s (v3 minimum, configs/coverage.json) against a real short stay

Usage:
  python scripts/sim/check_stay_forecast.py --tag _isd800        # after predict_hmm.py and make_coverage.py
  python scripts/sim/check_stay_forecast.py                      # 1732 m
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from mediedge import coverage  # noqa: E402

PRED_DIR = ROOT / "results" / "predictions"


def with_truth(pred: pd.DataFrame, cov: pd.DataFrame) -> pd.DataFrame:
    edge = cov[cov.level == "edge"]
    parts = []
    for tid, p in pred.groupby("trip_id", sort=False):
        p = p.sort_values("t_trip_s").reset_index(drop=True)
        parts.append(pd.concat([p, coverage.next_stays(edge[edge.trip_id == tid], p.t_trip_s.to_numpy())], axis=1))
    return pd.concat(parts, ignore_index=True)


def check(d: pd.DataFrame, horizon_s: float, short_s: float) -> dict:
    due = d[d.real_in_s <= horizon_s]
    right = due[due.pred_next_edge == due.real_next]
    mid = right[~right.real_last.astype(bool)]
    closed = mid[~mid.stay_open.astype(bool) & mid.stay_s.notna()]
    err = (closed.stay_s - closed.real_dwell_s)
    last = right[right.real_last.astype(bool)]
    ps, rs = closed.stay_s < short_s, closed.real_dwell_s < short_s
    return {"seconds due": len(due), "right next server": len(right) / len(due) if len(due) else np.nan,
            "stay forecast (closed)": len(closed) / len(mid) if len(mid) else np.nan,
            "stay error median s": err.abs().median(), "stay error p90 s": err.abs().quantile(0.9),
            "within 10 s": (err.abs() <= 10).mean(), "bias median s": err.median(),
            "hospital stays open": last.stay_open.astype(bool).mean() if len(last) else np.nan,
            "after right": (mid.after_edge == mid.real_after).mean() if len(mid) else np.nan,
            "short: real short seconds": int(rs.sum()), "short: found": (ps & rs).sum() / rs.sum() if rs.sum() else np.nan,
            "short: false alarms": (ps & ~rs).sum() / ps.sum() if ps.sum() else np.nan}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tag", default="", help="layout suffix, e.g. _isd800")
    ap.add_argument("--pred", type=Path, nargs="*", help="prediction files (default: hmm and road_next of the tag)")
    ap.add_argument("--coverage", type=Path, help="default: data/processed/coverage<tag>_a3.csv")
    ap.add_argument("--horizon", type=float, default=60.0)
    a = ap.parse_args()

    cov_file = a.coverage or ROOT / "data" / "processed" / f"coverage{a.tag}_a3.csv"
    files = a.pred or [PRED_DIR / f"{n}{a.tag}_a3.csv" for n in ("hmm", "road_next")]
    for f in [cov_file, *files]:
        if not f.is_file():
            sys.exit(f"[stop] {f} not found: run make_coverage.py and predict_hmm.py first")
    cov = pd.read_csv(cov_file)
    short_s = coverage.min_dwell(*(coverage.load_config()[k] for k in ("prep_time_s", "margin_s", "floor_s")))
    rows = {}
    for f in files:
        pred = pd.read_csv(f)
        if "stay_s" not in pred.columns:
            sys.exit(f"[stop] {f.name} has no stay_s: re-run predict_hmm.py")
        if set(pred.trip_id) - set(cov.trip_id):
            sys.exit(f"[stop] {f.name} and {cov_file.name} have different trips (other layout?)")
        d = with_truth(pred, cov)
        rows[f.stem] = check(d, a.horizon, short_s)
        for lvl, g in d.groupby(d.trip_id.str.split("-").str[0]):
            rows[f"{f.stem} {lvl}"] = check(g, a.horizon, short_s)
    t = pd.DataFrame(rows)
    print(f"{cov_file.name}: real stays; seconds with a real edge change within {a.horizon:g} s; short = under {short_s:g} s")
    print(t.to_string(float_format=lambda v: f"{v:.3f}"))
    out = ROOT / "results" / "scores" / f"stay_forecast{a.tag}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    t.T.to_csv(out)
    print(f"[ok] {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
