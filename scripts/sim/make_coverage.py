"""Coverage analyser: dwell table per trip, per site and per edge server (Phase 3 task 4, #77; src/mediedge/coverage.py).

Reads the per-second serving site (the same handover source as the labels: A3 by default), finds the stays with the
answer key's rule (visits under min_visit_s are bounces), joins them per edge server, marks the short ones (v3 rule,
configs/coverage.json) and checks them against the labels: every move between two site stays must be a real move of
the labels at the same second, and every move between two edge stays a migration.

Output (in git, like the labels): data/processed/coverage<tag>_<source>.csv, one row per stay:
    trip_id, traffic, seed, level (site / edge), unit, order, entry_s, exit_s, dwell_s, first, last, short

Usage:
  python scripts/sim/make_coverage.py                    # 1732 m, A3 (data/processed/a3/, site_labels_a3.csv)
  python scripts/sim/make_coverage.py --traces data/processed/traces_isd800 --a3 data/processed/a3_isd800 \
      --edge-map data/processed/edge_groups_isd800.csv --tag _isd800
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts" / "sim"))
import make_site_labels as msl  # noqa: E402
from mediedge import coverage  # noqa: E402
from mediedge.preparations import PREP_TIMES_S  # noqa: E402

OUT_DIR = ROOT / "data" / "processed"


def build(df: pd.DataFrame, edge: dict, min_visit_s: int, min_dwell_s: float) -> pd.DataFrame:
    parts = []
    for tid, tr in df.groupby("trip_id", sort=True):
        s = coverage.site_stays(tr.t_trip_s.to_numpy(), tr.serving_site.to_numpy(), min_visit_s)
        e = coverage.edge_stays(s, edge)
        head = {"trip_id": tid, "traffic": tr.traffic.iat[0], "seed": int(tr.seed.iat[0])}
        for level, st in (("site", s), ("edge", e)):
            parts.append(st.assign(short=coverage.mark_short(st, min_dwell_s)).assign(level=level, **head))
    cols = ["trip_id", "traffic", "seed", "level", *coverage.STAY_COLS, "short"]
    return pd.concat(parts, ignore_index=True)[cols]


def moves(stays: pd.DataFrame) -> pd.DataFrame:
    """Moves between consecutive stays: trip_id, t_trip_s, from, to."""
    s = stays.sort_values(["trip_id", "order"])
    prev = s.groupby("trip_id").unit.shift()
    m = s[prev.notna()]
    return pd.DataFrame({"trip_id": m.trip_id, "t_trip_s": m.entry_s.astype(int), "from": prev[prev.notna()],
                         "to": m.unit}).reset_index(drop=True)


def check(cov: pd.DataFrame, labels: pd.DataFrame, span: pd.Series) -> list[str]:
    """Differences to the labels (empty = the stays match the answer key). span: recorded seconds per trip
    (last second - first second + 1); the stays of a trip must add up to it."""
    problems = []
    key = ["trip_id", "t_trip_s", "from", "to"]
    real = labels[labels.real == 1]
    want = {"site": pd.DataFrame({"trip_id": real.trip_id, "t_trip_s": real.t_trip_s, "from": real.real_from,
                                  "to": real.to_site}),
            "edge": pd.DataFrame({"trip_id": real.trip_id[real.migration == 1],
                                  "t_trip_s": real.t_trip_s[real.migration == 1],
                                  "from": real.from_edge[real.migration == 1], "to": real.to_edge[real.migration == 1]})}
    for level, w in want.items():
        got = moves(cov[cov.level == level])
        both = got.merge(w, on=key, how="outer", indicator=True)
        extra, missing = (both._merge == "left_only").sum(), (both._merge == "right_only").sum()
        if extra or missing:
            problems.append(f"{level}: {extra} moves not in the labels, {missing} label moves not found")
    dur = cov[cov.level == "site"].groupby("trip_id").dwell_s.sum()
    bad = (dur.reindex(span.index).to_numpy() != span.to_numpy()).sum()
    if bad:
        problems.append(f"{bad} trips where the stays do not add up to the recorded seconds")
    return problems


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", choices=["simu5g", "a3"], default="a3", help="handover source, as the labels")
    ap.add_argument("--traces", type=Path, default=msl.TRACES, help="folder with trace_*.csv (one layout)")
    ap.add_argument("--a3", type=Path, default=msl.A3_DIR, help="folder with a3_serving.csv (source a3)")
    ap.add_argument("--edge-map", type=Path, help="CSV site_id,edge_id (default: one edge server per site)")
    ap.add_argument("--tag", default="", help="layout suffix, e.g. _isd800 (also picks the labels)")
    ap.add_argument("--labels", type=Path, help="site_labels*.csv to check against (default: from --tag, --source)")
    ap.add_argument("--config", type=Path, default=coverage.CONFIG_FILE)
    a = ap.parse_args()

    cfg = coverage.load_config(a.config)
    if cfg["min_visit_s"] != msl.MIN_VISIT_S:
        sys.exit(f"[stop] min_visit_s {cfg['min_visit_s']} differs from the labels' MIN_VISIT_S {msl.MIN_VISIT_S}")
    suffix = a.tag + ("" if a.source == "simu5g" else f"_{a.source}")
    labels_file = a.labels or OUT_DIR / f"site_labels{suffix}.csv"
    trips_file = labels_file.with_name(labels_file.name.replace("site_labels", "site_labels_trips", 1))
    if not labels_file.is_file() or not trips_file.is_file():
        sys.exit(f"[stop] need {labels_file.name} and {trips_file.name}: run make_site_labels.py first")

    df = msl.load_simu5g(a.traces) if a.source == "simu5g" else msl.load_a3(a.traces, a.a3)
    edge = msl.edge_servers(set(df.serving_site), a.edge_map)
    m = coverage.min_dwell(cfg["prep_time_s"], cfg["margin_s"], cfg["floor_s"])
    cov = build(df, edge, cfg["min_visit_s"], m)

    labels = pd.read_csv(labels_file, dtype={"from_site": str, "to_site": str}, keep_default_na=False)
    labels["real"] = labels.real.astype(int)
    labels["migration"] = labels.migration.astype(int)
    trips = pd.read_csv(trips_file)
    if set(trips.trip_id) != set(df.trip_id):
        sys.exit(f"[stop] the traces and {trips_file.name} have different trips (other layout?)")
    t = df.groupby("trip_id").t_trip_s
    late = t.min()[t.min() > 0]
    for tid, first in late.items():
        print(f"note: {tid}: the trace starts at second {first:g}; its first stay starts there "
              f"(the labels count the trip from 0)")
    problems = check(cov, labels, t.max() - t.min() + 1)
    if problems:
        sys.exit("[stop] the stays do not match the labels:\n  " + "\n  ".join(problems))

    out = OUT_DIR / f"coverage{suffix}.csv"
    cov.to_csv(out, index=False)
    print(f"[ok] {out.relative_to(ROOT)}: {cov.trip_id.nunique()} trips; matches {labels_file.name} "
          f"(every real move and migration, same seconds). Short = dwell under {m:g} s"
          + (" (floor: preparation time not measured, 0007)" if cfg["prep_time_s"] is None else ""))
    for level in ("site", "edge"):
        c = cov[cov.level == level]
        later = c[coverage.middle(c)]
        print(f"\n{level}: {len(c)} stays, {len(later)} between two moves; dwell median {later.dwell_s.median():.0f} s, "
              f"10 % under {later.dwell_s.quantile(0.1):.0f} s; short {int(later.short.sum())} "
              f"({later.short.mean():.1%})")
        for lvl, g in later.groupby("traffic"):
            print(f"  {lvl}: {len(g)} stays, dwell median {g.dwell_s.median():.0f} s, short {g.short.mean():.1%}")
        t = coverage.short_for(c, PREP_TIMES_S, cfg["margin_s"], cfg["floor_s"])
        print("  test preparation times (0017): " + "; ".join(
            f"{r.prep_time_s:g} s -> under {r.min_dwell_s:g} s: {r.short} ({r.short_share:.1%})"
            for r in t.itertuples()))


if __name__ == "__main__":
    main()
