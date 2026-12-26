"""Ground-truth site-change labels for every trip (Phase 2 task 4, #66).

The decision layer must prepare the medical agent at the next tower site (where the edge server sits). This script
lists, for every trip, the site changes it is scored on:

- every site change of the handover source (one row each), with its ping-pong flag, and
- which of them is a **real move**: site visits shorter than MIN_VISIT_S seconds are ignored (the ambulance only
  bounced through), except the first and last site of the trip. A real move from site A to site B is marked on the
  first change into B after the ambulance's last long stay at A. Same rule as EXP-004's "192 site changes, 1.07 per
  trip, 33 trips stay on one site".
- whether a real move is a **migration**: the edge server changes. By default every site has its own edge server,
  for any layout (7 sites at 1732 m, more at 600-700 m). To group sites (decision 0013 open question 2), pass a
  CSV site_id,edge_id with --edge-map; sites not listed in it keep their own server.

Handover source:
  simu5g  the serving cell in the task 4 traces (Simu5G's own rule, EXP-004)
  a3      the A3 replay of task 2 (#64, data.md §10): <a3 folder>/a3_serving.csv from make_a3_handovers.py,
          joined to the traces on trip_id + time_s (A3 values: configs/a3.json, decided in #63)

Outputs (data/processed/, <tag> and _<source> only when given / not simu5g):
  site_labels<tag>.csv        one row per site change
  site_labels_trips<tag>.csv  one row per trip (also the trips without a change)

Usage:
  python scripts/sim/make_site_labels.py                  # source simu5g, traces of the working network
  python scripts/sim/make_site_labels.py --source a3      # after make_a3_handovers.py (data/processed/a3/)
  python scripts/sim/make_site_labels.py --traces data/processed/traces_isd600 --tag _isd600   # another layout
  python scripts/sim/make_site_labels.py --edge-map sim/edge_groups.csv --tag _grouped         # grouped servers
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
TRACES = ROOT / "data" / "processed" / "traces"
A3_DIR = ROOT / "data" / "processed" / "a3"
OUT_DIR = ROOT / "data" / "processed"
MIN_VISIT_S = 10       # a site visit shorter than this (in trace seconds) is a bounce, not a real move
TRACE_COLS = ["trip_id", "traffic", "seed", "amb", "time_s", "t_trip_s", "serving_site", "ping_pong"]


def load_simu5g(traces: Path) -> pd.DataFrame:
    """Per-second serving site of every trip, from the task 4 traces."""
    files = sorted(traces.glob("trace_*.csv"))
    if not files:
        sys.exit(f"no traces in {traces}")
    df = pd.concat([pd.read_csv(p, usecols=TRACE_COLS) for p in files], ignore_index=True)
    return df.sort_values(["trip_id", "t_trip_s"]).reset_index(drop=True)


def load_a3(traces: Path, a3_dir: Path) -> pd.DataFrame:
    """Per-second serving site of every trip under A3: a3_serving.csv joined to the traces on trip_id + time_s."""
    f = a3_dir / "a3_serving.csv"
    if not f.is_file():
        sys.exit(f"no {f}: run scripts/sim/make_a3_handovers.py first (A3 values in configs/a3.json, #63)")
    a3 = pd.read_csv(f, usecols=["trip_id", "time_s", "a3_serving_site", "a3_ping_pong"], keep_default_na=False)
    return from_a3(load_simu5g(traces), a3)


def from_a3(trace: pd.DataFrame, a3: pd.DataFrame) -> pd.DataFrame:
    """Replace the Simu5G serving site and ping-pong flag of the traces with A3's (same rows, same columns)."""
    df = trace.drop(columns=["serving_site", "ping_pong"]).merge(
        a3.rename(columns={"a3_serving_site": "serving_site", "a3_ping_pong": "ping_pong"}),
        on=["trip_id", "time_s"], how="left", validate="one_to_one")
    if df.serving_site.isna().any() or (df.serving_site == "").any():
        sys.exit("A3 output does not cover every trace row (other traces or an old A3 run?)")
    return df[TRACE_COLS].sort_values(["trip_id", "t_trip_s"]).reset_index(drop=True)


def visits(tr: pd.DataFrame) -> list[dict]:
    """Stays on one site: [{site, start, end, n}] in time order (n = trace seconds on the site)."""
    out = []
    for t, site in zip(tr.t_trip_s, tr.serving_site):
        if out and out[-1]["site"] == site:
            out[-1]["end"] = t
            out[-1]["n"] += 1
        else:
            out.append({"site": site, "start": t, "end": t, "n": 1})
    return out


def real_moves(v: list[dict]) -> list[tuple]:
    """(from site, end of the long stay there, to site, start of the long stay there) per real move."""
    kept = [x for i, x in enumerate(v) if x["n"] >= MIN_VISIT_S or i in (0, len(v) - 1)]
    merged = []
    for x in kept:
        if merged and merged[-1]["site"] == x["site"]:
            merged[-1] = {**merged[-1], "end": x["end"]}
        else:
            merged.append(dict(x))
    return [(a["site"], a["end"], b["site"], b["start"]) for a, b in zip(merged, merged[1:])]


def label_trip(tr: pd.DataFrame, edge: dict) -> tuple[list[dict], dict]:
    t = tr.t_trip_s.to_numpy()
    site = tr.serving_site.to_numpy()
    change = [i for i in range(1, len(tr)) if site[i] != site[i - 1]]
    rows = {i: {"t_trip_s": int(t[i]), "time_s": int(tr.time_s.iat[i]), "from_site": site[i - 1],
                "to_site": site[i], "ping_pong": int(tr.ping_pong.iat[i]), "real": 0, "real_from": "",
                "from_edge": edge[site[i - 1]], "to_edge": edge[site[i]], "migration": 0} for i in change}
    for a, a_end, b, b_start in real_moves(visits(tr)):
        # the first change into B after the last long stay at A
        i = next(i for i in change if a_end < t[i] <= b_start and site[i] == b)
        rows[i].update(real=1, real_from=a, migration=int(edge[a] != edge[b]))
    first = tr.iloc[0]
    labels = [{"trip_id": first.trip_id, "traffic": first.traffic, "seed": int(first.seed), "amb": first.amb, **r}
              for r in rows.values()]
    trip = {"trip_id": first.trip_id, "traffic": first.traffic, "seed": int(first.seed), "amb": first.amb,
            "duration_s": int(t[-1]) + 1, "first_site": site[0], "last_site": site[-1],
            "site_changes": len(rows), "real_moves": sum(r["real"] for r in rows.values()),
            "migrations": sum(r["migration"] for r in rows.values())}
    return labels, trip


def edge_servers(sites, edge_map: Path | None = None) -> dict:
    """site -> edge server: one per site, unless edge_map (CSV site_id,edge_id) groups some."""
    edge = {s: f"E-{s}" for s in sorted(sites)}
    if edge_map:
        given = dict(pd.read_csv(edge_map).itertuples(index=False))
        unknown = sorted(set(given) - set(edge))
        if unknown:
            print(f"note: sites in {edge_map} not in these traces (other layout?): {unknown}")
        edge.update({s: e for s, e in given.items() if s in edge})
    return edge


def build(df: pd.DataFrame, edge: dict, source: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Labels (one row per site change) and trips (one row per trip) for a per-second serving-site table."""
    labels, trips = [], []
    for _, tr in df.groupby("trip_id", sort=True):
        lab, trip = label_trip(tr.reset_index(drop=True), edge)
        labels += lab
        trips.append(trip)
    cols = ["trip_id", "traffic", "seed", "amb", "t_trip_s", "time_s", "from_site", "to_site", "ping_pong", "real",
            "real_from", "from_edge", "to_edge", "migration"]
    return pd.DataFrame(labels, columns=cols).assign(source=source), pd.DataFrame(trips).assign(source=source)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--source", choices=["simu5g", "a3"], default="simu5g")
    ap.add_argument("--traces", type=Path, default=TRACES, help="folder with trace_*.csv (one layout)")
    ap.add_argument("--tag", default="", help="suffix for the output files, e.g. _isd600")
    ap.add_argument("--edge-map", type=Path, help="CSV site_id,edge_id to group sites (default: one per site)")
    ap.add_argument("--a3", type=Path, default=A3_DIR, help="folder with a3_serving.csv (source a3)")
    args = ap.parse_args()

    df = load_simu5g(args.traces) if args.source == "simu5g" else load_a3(args.traces, args.a3)
    edge = edge_servers(set(df.serving_site), args.edge_map)
    print(f"{len(edge)} sites, {len(set(edge.values()))} edge servers")
    labels, trips = build(df, edge, args.source)

    suffix = args.tag + ("" if args.source == "simu5g" else f"_{args.source}")
    labels.to_csv(OUT_DIR / f"site_labels{suffix}.csv", index=False)
    trips.to_csv(OUT_DIR / f"site_labels_trips{suffix}.csv", index=False)

    n = len(trips)
    print(f"source {args.source}: {n} trips, {len(labels)} site changes "
          f"({labels.ping_pong.sum()} ping-pong), {labels.real.sum()} real moves "
          f"({labels.real.sum() / n:.2f} per trip), {labels.migration.sum()} migrations, "
          f"{(trips.real_moves == 0).sum()} trips without a real move")
    for lvl, g in trips.groupby("traffic"):
        print(f"  {lvl}: {len(g)} trips, {g.site_changes.sum()} site changes, {g.real_moves.sum()} real moves")


if __name__ == "__main__":
    main()
