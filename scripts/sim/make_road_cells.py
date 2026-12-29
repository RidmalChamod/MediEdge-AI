"""Road -> serving cell map from the task 4 traces, and the next-site-change check (task 5 part 3, #44, 0014).

For every road: the cell and site that served the ambulances there most often, and how often (share of trace
seconds). Seconds inside a junction count for the road the ambulance drives into (same mapping as RoadGraph). Roads
no ambulance drove get the values of the nearest driven road (by road midpoint); `source` says which.

One site per road is enough: splitting roads into 50 m or 25 m pieces did not improve the timing of the next site
change (median error 2.2 s per road vs 1.9-2.6 s per piece, leave one seed out).

Check (leave one seed out): from each second, follow the route with RoadGraph.next_site_change() and compare with
the real next site change in the trace: is it seen within 60 s, is the predicted site right, how far off is the time.

Usage:
  python scripts/sim/make_road_cells.py            # writes data/processed/road_cells.csv and prints the check
  python scripts/sim/make_road_cells.py --traces data/processed/traces_isd800 --source a3 --a3 data/processed/a3_isd800 \
      --speeds data/processed/road_speeds_isd800.csv --out data/processed/road_cells_isd800_a3.csv    # another layout
--source must match the labels the map is used with (data.md §11): Simu5G's serving cell, or A3's.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts" / "sim"))
from make_road_speeds import TRACES, load  # noqa: E402  (traces with edge, pos_m; junctions mapped)
from mediedge.road_graph import CELLS_FILE, SPEEDS_FILE, RoadGraph  # noqa: E402

HORIZON_S = 60.0       # look-ahead used in the check


def top(s: pd.Series) -> tuple:
    vc = s.value_counts()
    return vc.index[0], vc.iloc[0] / vc.sum()


def fit(g: RoadGraph, df: pd.DataFrame) -> pd.DataFrame:
    """One row per road of the net: main cell and site, their share, and where the values come from."""
    rows = []
    for edge, d in df.groupby("edge"):
        cell, cs = top(d.serving_cell)
        site, ss = top(d.serving_site)
        rows.append((edge, cell, round(cs, 3), site, round(ss, 3), len(d), d.trip_id.nunique(), "trace"))
    t = pd.DataFrame(rows, columns=["road_id", "cell_id", "cell_share", "site_id", "site_share", "seconds", "trips",
                                    "source"])
    # roads without trace data: nearest driven road by road midpoint (net coordinates)
    mid = {e.getID(): e.getShape()[len(e.getShape()) // 2] for e in g.net.getEdges()}
    known = t.road_id.to_numpy()
    kxy = np.array([mid[k] for k in known])
    missing = [e for e in mid if e not in set(known)]
    near = [known[np.argmin(((kxy - mid[e]) ** 2).sum(axis=1))] for e in missing]
    k = t.set_index("road_id")
    fill = pd.DataFrame({"road_id": missing, "cell_id": k.cell_id[near].to_numpy(), "cell_share": np.nan,
                         "site_id": k.site_id[near].to_numpy(), "site_share": np.nan, "seconds": 0, "trips": 0,
                         "source": [f"nearest {n}" for n in near]})
    return pd.concat([t, fill], ignore_index=True).sort_values("road_id").reset_index(drop=True)


def real_next_change(df: pd.DataFrame) -> pd.DataFrame:
    """Seconds until the next site change in the trace, and the site it changes to (NaN/None if none)."""
    dt, to = np.full(len(df), np.nan), np.full(len(df), None, dtype=object)
    for _, idx in df.groupby("trip_id").indices.items():
        t, sc, site = df.time_s.to_numpy()[idx], df.site_change.to_numpy()[idx], df.serving_site.to_numpy()[idx]
        nt, ns = np.nan, None
        for i in range(len(idx) - 1, -1, -1):
            dt[idx[i]], to[idx[i]] = nt - t[i], ns
            if sc[i] == 1:
                nt, ns = t[i], site[i]
    return df.assign(real_dt=dt, real_site=to)


def check(g: RoadGraph, test: pd.DataFrame) -> pd.DataFrame:
    pred = [g.next_site_change(e, p, s, horizon_s=2 * HORIZON_S)
            for e, p, s in zip(test.edge, test.pos_m, test.serving_site)]
    return test.assign(now_ok=[g.cell_of(e)["site_id"] == s for e, s in zip(test.edge, test.serving_site)],
                       pred_dt=[p[0] if p else np.inf for p in pred],
                       pred_site=[p[2] if p else None for p in pred])


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--traces", type=Path, default=TRACES, help="folder of trace_*.csv (one layout)")
    ap.add_argument("--source", choices=["simu5g", "a3"], default="simu5g", help="handover source of the map")
    ap.add_argument("--a3", type=Path, default=ROOT / "data" / "processed" / "a3",
                    help="folder with a3_serving.csv (--source a3)")
    ap.add_argument("--speeds", type=Path, default=SPEEDS_FILE, help="road speeds, for the check only")
    ap.add_argument("--out", type=Path, default=CELLS_FILE)
    args = ap.parse_args()
    files = sorted(args.traces.glob("trace_*.csv"))
    if not files:
        sys.exit(f"[stop] no trace_*.csv in {args.traces}")
    if not args.speeds.is_file():
        sys.exit(f"[stop] {args.speeds} not found: run make_road_speeds.py first")

    g0 = RoadGraph(cells_file=None)
    df = load(g0, args.traces)
    df = df.join(pd.concat([pd.read_csv(p, usecols=["serving_cell", "serving_site", "site_change"])
                            for p in files], ignore_index=True))
    if args.source == "a3":
        from predict_road_graph import use_a3  # here: that script imports fit() from this one
        df = use_a3(df, args.a3)
        before = df.groupby("trip_id").serving_site.shift()
        df["site_change"] = (before.notna() & (before != df.serving_site)).astype(int)
    df = real_next_change(df)

    res = []
    for seed in sorted(df.seed.unique()):
        t = fit(g0, df[df.seed != seed])
        res.append(check(RoadGraph(speeds_file=args.speeds, cells_file=None, cells=t), df[df.seed == seed]))
    r = pd.concat(res)
    soon = r[r.real_dt <= HORIZON_S]                       # a real site change comes within 60 s
    seen = soon[soon.pred_dt <= HORIZON_S]
    err = (seen.pred_dt - seen.real_dt).abs()
    quiet = r[~(r.real_dt <= 2 * HORIZON_S)]                # no real change within 120 s
    print(f"{len(r)} rows, leave one seed out:")
    print(f"  current site right (map of the road the ambulance is on): {r.now_ok.mean():.1%}")
    print(f"  real site change within {HORIZON_S:.0f} s: predicted within {HORIZON_S:.0f} s in {len(seen) / len(soon):.1%}; "
          f"right next site {(seen.pred_site == seen.real_site).mean():.1%}; time error median {err.median():.1f} s, "
          f"90th pct {err.quantile(.9):.1f} s")
    print(f"  no real change within {2 * HORIZON_S:.0f} s: false alarm within {HORIZON_S:.0f} s in "
          f"{(quiet.pred_dt <= HORIZON_S).mean():.1%}")

    t = fit(g0, df)
    t.to_csv(args.out, index=False)
    tr = t[t.source == "trace"]
    print(f"[ok] {len(t)} roads -> {args.out}: {len(tr)} from traces "
          f"(site share median {tr.site_share.median():.2f}, under 0.8 on {(tr.site_share < 0.8).sum()} roads), "
          f"{len(t) - len(tr)} from the nearest driven road")


if __name__ == "__main__":
    main()
