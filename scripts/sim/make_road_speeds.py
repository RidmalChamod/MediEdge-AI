"""Travel speed per road from the task 4 traces, and the ETA check (task 5 parts 2 and 4, #44, decision 0014).

Effective speed of a road = its length / mean time an ambulance spends on it per pass. Time = trace seconds on the
road, so waiting at red lights and in traffic counts; seconds inside a junction count for the road the ambulance
drives into (the same mapping RoadGraph uses), so junction time is not lost. Each trip's first and last road are
only partly driven and are left out. Roads passed by fewer than MIN_PASSES trips get speed limit x the median
measured/limit ratio of the roads with data.

Route check: for every trip, RoadGraph.route() from its first road must contain exactly the roads seen in the trace,
in the same order (roads crossed between two 1 s samples can be missing from the trace).

ETA check: leave one seed out (fit speeds on two seeds, test on the third, both traffic levels), so the error is not
measured on the data the speeds came from. Compared with speed limits only.

Usage:
  python scripts/sim/make_road_speeds.py            # writes data/processed/road_speeds.csv and prints the check
  python scripts/sim/make_road_speeds.py --traces data/processed/traces_isd800 --out data/processed/road_speeds_isd800.csv
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from mediedge.road_graph import AMBULANCE_MAX_SPEED, SPEEDS_FILE, RoadGraph  # noqa: E402

TRACES = ROOT / "data" / "processed" / "traces"
MIN_PASSES = 3         # trips that drove a road fully, needed to trust its measured speed
MIN_SPEED = 0.5        # m/s floor, so a road where ambulances mostly waited does not give an endless ETA


def load(g: RoadGraph, traces: Path = TRACES) -> pd.DataFrame:
    df = pd.concat([pd.read_csv(p, usecols=["trip_id", "traffic", "seed", "time_s", "utm_x", "utm_y", "road_id",
                                           "speed_mps"]) for p in sorted(traces.glob("trace_*.csv"))],
                   ignore_index=True)
    # junction -> the road it leads into, at position 0; normal roads: position from the UTM position
    edge, pos = [], []
    for r in df.itertuples():
        if r.road_id.startswith(":"):
            e, p = g.normal_edge(r.road_id)
        else:
            e, p = r.road_id, g.position_from_utm(r.road_id, r.utm_x, r.utm_y)
        edge.append(e)
        pos.append(p)
    df["edge"], df["pos_m"] = edge, pos
    # time left until the ambulance leaves the simulation at Gate 1 (it arrives within the second after its last row)
    df["left_s"] = df.groupby("trip_id").time_s.transform("max") + 0.5 - df.time_s
    return df


def fit(g: RoadGraph, df: pd.DataFrame) -> pd.DataFrame:
    """Speed table for every road of the net: measured where there is enough data, else limit x ratio."""
    first = df.groupby("trip_id").edge.transform("first")
    last = df.groupby("trip_id").edge.transform("last")
    full = df[(df.edge != first) & (df.edge != last)]             # roads driven from start to end
    m = full.groupby("edge").agg(seconds=("time_s", "size"), passes=("trip_id", "nunique"))
    rows = [{"road_id": e.getID(), "length_m": round(e.getLength(), 1), "limit_mps": round(e.getSpeed(), 2)}
            for e in g.net.getEdges()]
    t = pd.DataFrame(rows).set_index("road_id").join(m)
    t[["seconds", "passes"]] = t[["seconds", "passes"]].fillna(0).astype(int)
    t["time_s"] = (t.seconds / t.passes.replace(0, np.nan)).round(2)   # mean seconds per pass
    measured = t.length_m / t.time_s
    ok = t.passes >= MIN_PASSES
    ratio = float((measured[ok] / t.limit_mps[ok]).median())
    t["speed_mps"] = np.where(ok, measured.clip(lower=MIN_SPEED, upper=AMBULANCE_MAX_SPEED),
                              t.limit_mps * ratio).round(2)
    t["source"] = np.where(ok, "trace", "limit x %.2f" % ratio)
    return t.reset_index()


def route_check(g: RoadGraph, df: pd.DataFrame) -> None:
    """Route from each trip's first road vs the roads driven in the trace (junction rows left out)."""
    same, missing = 0, []
    bad = []
    for trip, d in df[~df.road_id.str.startswith(":")].groupby("trip_id", sort=False):
        driven = d.road_id[d.road_id != d.road_id.shift()].tolist()
        planned, _ = g.route(driven[0])
        it = iter(planned)
        in_order = all(e in it for e in driven)          # driven is an ordered subsequence of planned
        if in_order:
            same += 1
            missing += [g.net.getEdge(e).getLength() for e in set(planned) - set(driven)]
        else:
            bad.append(trip)
    n = same + len(bad)
    print(f"Route check: {same}/{n} trips drove exactly the predicted route, in order"
          + (f"; different: {bad}" if bad else "")
          + (f" | roads not sampled (crossed between two seconds): {len(missing)}, all <= {max(missing):.1f} m"
             if missing else ""))


def eta_errors(g: RoadGraph, df: pd.DataFrame) -> pd.DataFrame:
    eta = np.array([g.eta(e, p) for e, p in zip(df.edge, df.pos_m)])
    return df.assign(eta_s=eta, err_s=eta - df.left_s)


def summary(e: pd.DataFrame, label: str) -> None:
    a = e.err_s.abs()
    rel = (e.err_s / e.left_s.clip(lower=30)).abs()     # relative error; floor 30 s so the last seconds do not dominate
    bands = pd.cut(e.left_s, [0, 60, 180, 1e9], labels=["<1 min", "1-3 min", ">3 min"])
    by = e.assign(a=a).groupby(bands, observed=True).a.median().round(0).astype(int).to_dict()
    print(f"  {label:<26} median |error| {a.median():5.1f} s, 90th pct {a.quantile(.9):5.1f} s, "
          f"median bias {e.err_s.median():+6.1f} s, median rel. {rel.median():5.1%} | by time left {by}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--traces", type=Path, default=TRACES, help="folder of trace_*.csv (one layout)")
    ap.add_argument("--out", type=Path, default=SPEEDS_FILE)
    args = ap.parse_args()
    if not list(args.traces.glob("trace_*.csv")):
        sys.exit(f"[stop] no trace_*.csv in {args.traces}")

    g = RoadGraph(speeds_file=None)          # speed limits only
    df = load(g, args.traces)
    print(f"{len(df)} rows, {df.trip_id.nunique()} trips, {df.edge.nunique()} roads driven")
    route_check(g, df)

    print("ETA error (estimate - real time left), leave one seed out:")
    base, fitted = [], []
    for seed in sorted(df.seed.unique()):
        train, test = df[df.seed != seed], df[df.seed == seed]
        t = fit(g, train)
        gs = RoadGraph(speeds_file=None, speeds=dict(zip(t.road_id, t.speed_mps)))
        base.append(eta_errors(g, test))
        fitted.append(eta_errors(gs, test))
    base, fitted = pd.concat(base), pd.concat(fitted)
    summary(base, "speed limits")
    summary(fitted, "trace speeds")
    for lvl in ("offpeak", "peak"):
        summary(fitted[fitted.traffic == lvl], f"trace speeds, {lvl}")

    t = fit(g, df)
    t.to_csv(args.out, index=False)
    used = t[t.passes > 0]
    print(f"[ok] {len(t)} roads -> {args.out}: {int((t.source == 'trace').sum())} measured "
          f"(of {len(used)} driven), fallback {t.source[t.source != 'trace'].iloc[0]}; "
          f"median measured speed {t.speed_mps[t.source == 'trace'].median():.1f} m/s")


if __name__ == "__main__":
    main()
