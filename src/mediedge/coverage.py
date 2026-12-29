"""Coverage analyser: entry, exit and dwell time per site and per edge server along each trip (Phase 3 task 4, #77).

A **stay** is the time the ambulance spends on one site (or one edge server) between two real moves of the answer
key (data.md §9): site visits shorter than min_visit_s are bounces, not stays, and are counted in the stay before
them (the same rule as scripts/sim/make_site_labels.py, so the stays match the labels' real moves one for one).

- site stays:  entry = the second of the real move into the site (0 for the first site), exit = the second before
               the next real move (the last second of the trip for the last site), dwell = exit - entry + 1.
- edge stays:  consecutive site stays on the same edge server joined. A move between edge stays is a migration.

A stay is **short** when its dwell is under the v3 minimum: max(prep_time + margin + 5, floor) seconds
(v3: margin 5 s, floor 15 s; decision 0018 choice 7). The preparation time is not measured yet (0007), so the floor
alone is used until then, and short_for() gives the share for the test preparation times of 0017.
The first and last stays of a trip are never short: the ambulance starts at the first (nothing is prepared for it),
and the trip ends at the last, the hospital, so its dwell is cut off at arrival while the ambulance stays on.

Nothing here assumes a layout: sites and edge servers come from the files.

    from mediedge.coverage import site_stays, edge_stays, min_dwell
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from mediedge.config import REPO_ROOT

CONFIG_FILE = REPO_ROOT / "configs" / "coverage.json"
STAY_COLS = ["unit", "order", "entry_s", "exit_s", "dwell_s", "first", "last"]


def load_config(path: Path | str = CONFIG_FILE) -> dict:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    cfg = {k: v for k, v in raw.items() if not k.startswith("_")}
    need = {"min_visit_s", "prep_time_s", "margin_s", "floor_s"}
    missing = need - set(cfg)
    if missing:
        raise ValueError(f"{path}: missing {sorted(missing)}")
    if cfg["prep_time_s"] is not None and cfg["prep_time_s"] < 0:
        raise ValueError(f"{path}: prep_time_s must be null (not measured) or 0 or more")
    if cfg["min_visit_s"] < 1 or cfg["floor_s"] < 0 or cfg["margin_s"] < 0:
        raise ValueError(f"{path}: min_visit_s must be 1 or more, floor_s and margin_s 0 or more")
    return cfg


def min_dwell(prep_time_s: float | None, margin_s: float, floor_s: float) -> float:
    """v3 rule: a stay shorter than this is not worth preparing. No preparation time (not measured): the floor."""
    if prep_time_s is None:
        return float(floor_s)
    return float(max(prep_time_s + margin_s + 5, floor_s))


def site_stays(t: np.ndarray, site: np.ndarray, min_visit_s: int) -> pd.DataFrame:
    """Stays of one trip from its per-second serving site (t in order, one row per second)."""
    t = np.asarray(t)
    site = np.asarray(site, dtype=object)
    if len(t) == 0:
        return pd.DataFrame(columns=STAY_COLS)
    visits = []                                         # [site, start, end, seconds]
    for ti, s in zip(t, site):
        if visits and visits[-1][0] == s:
            visits[-1][2] = ti
            visits[-1][3] += 1
        else:
            visits.append([s, ti, ti, 1])
    kept = [v for i, v in enumerate(visits) if v[3] >= min_visit_s or i in (0, len(visits) - 1)]
    merged = []
    for v in kept:
        if merged and merged[-1][0] == v[0]:
            merged[-1][2] = v[2]
        else:
            merged.append(list(v))
    entries = [int(t[0])]
    for a, b in zip(merged, merged[1:]):
        after = (t > a[2]) & (site == b[0])             # the first change into b after the last long stay at a
        entries.append(int(t[after][0]))
    exits = [e - 1 for e in entries[1:]] + [int(t[-1])]
    n = len(merged)
    return pd.DataFrame({"unit": [m[0] for m in merged], "order": range(n), "entry_s": entries, "exit_s": exits,
                         "dwell_s": np.array(exits) - np.array(entries) + 1,
                         "first": [i == 0 for i in range(n)], "last": [i == n - 1 for i in range(n)]})


def edge_stays(stays: pd.DataFrame, edge_of: dict) -> pd.DataFrame:
    """Site stays of one trip joined into edge server stays (sites not in edge_of keep their own, E-<site>)."""
    if stays.empty:
        return pd.DataFrame(columns=STAY_COLS)
    e = stays.unit.map(lambda s: edge_of.get(s, f"E-{s}"))
    block = (e != e.shift()).cumsum()
    g = stays.assign(unit=e).groupby(block, sort=False)
    out = pd.DataFrame({"unit": g.unit.first(), "entry_s": g.entry_s.first(), "exit_s": g.exit_s.last()})
    out = out.reset_index(drop=True)
    n = len(out)
    out.insert(1, "order", range(n))
    out["dwell_s"] = out.exit_s - out.entry_s + 1
    out["first"] = [i == 0 for i in range(n)]
    out["last"] = [i == n - 1 for i in range(n)]
    return out[STAY_COLS]


def middle(stays: pd.DataFrame) -> pd.Series:
    """True for the stays between two moves (not the first or the last of a trip): the ones a short dwell can skip."""
    return ~stays["first"].astype(bool) & ~stays["last"].astype(bool)


def mark_short(stays: pd.DataFrame, min_dwell_s: float) -> pd.Series:
    """True for stays shorter than min_dwell_s, only between two moves (see middle())."""
    return (stays.dwell_s < min_dwell_s) & middle(stays)


def short_for(stays: pd.DataFrame, prep_times_s, margin_s: float, floor_s: float) -> pd.DataFrame:
    """For each test preparation time: the v3 minimum and how many stays between two moves are shorter."""
    later = stays[middle(stays)]
    rows = []
    for p in prep_times_s:
        m = min_dwell(p, margin_s, floor_s)
        rows.append({"prep_time_s": p, "min_dwell_s": m, "stays": len(later),
                     "short": int((later.dwell_s < m).sum()),
                     "short_share": (later.dwell_s < m).mean() if len(later) else np.nan})
    return pd.DataFrame(rows)


def next_stays(stays: pd.DataFrame, t: np.ndarray) -> pd.DataFrame:
    """The real next stay for each second t of one trip (stays of one trip and level, in order): the stay that starts
    after t, with its unit, seconds until it starts, dwell, whether it is the trip's last, and the unit after it.
    For checking forecasts only: these are known after the trip."""
    st = stays.sort_values("order")
    entry = st.entry_s.to_numpy()
    k = np.searchsorted(entry, np.asarray(t), side="right")      # first stay starting after t
    n = len(st)
    has = k < n
    kk = np.minimum(k, n - 1)
    unit = st.unit.to_numpy(dtype=object)
    after = np.append(unit[1:], None)
    return pd.DataFrame({"real_next": np.where(has, unit[kk], None),
                         "real_in_s": np.where(has, entry[kk] - np.asarray(t), np.nan),
                         "real_dwell_s": np.where(has, st.dwell_s.to_numpy()[kk], np.nan),
                         "real_last": np.where(has, st["last"].to_numpy(dtype=bool)[kk], False),
                         "real_after": np.where(has, after[kk], None)})
