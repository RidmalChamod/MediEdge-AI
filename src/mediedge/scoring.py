"""Scoring tool for next-site predictors (Phase 3 task 2, #75).

Scores any predictor (HMM, road graph, baselines) against the site-change labels (docs/data.md §9), so every method
is measured the same way. Two levels:

- **site:** the next tower site the ambulance moves to.
- **edge:** the next edge server it moves to. Only an edge change needs a migration; a site change inside one edge
  group does not (the supervisor: one edge server per group of sites).

Predictions: one row per second of a trip (columns PRED_COLS):

    trip_id, t_trip_s, pred_site, pred_in_s [, prob] [, pred_edge, pred_edge_in_s]

pred_site = the site the predictor expects next, pred_in_s = in how many seconds; empty / NaN = no change expected.
Without pred_edge columns, the edge prediction is the edge of pred_site, and only when it differs from the current
edge (a predicted move inside the edge group is not a migration).

Definitions (the same as EXP-005, scripts/sim/make_road_cells.py, so its numbers can be reproduced), for horizon H:

- due:          the next change comes within H seconds
- seen:         due, and the predictor expects a change within H
- right:        seen, and the predicted target is the real next target
- time error:   |pred_in_s - real seconds to the change| on the seen rows
- false alarm:  rows with no change within 2H where the predictor expects one within H
- lead:         per change, the seconds before it during which the right target was expected within H without a
                break (up to the second before the change); missed = lead 0

Nothing here assumes a layout or a number of sites, cells, seeds or trips: sites and edges come from the files.

    from mediedge.scoring import load_labels, truth_table, score, seed_folds
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

PRED_COLS = ["trip_id", "t_trip_s", "pred_site", "pred_in_s"]
LEVELS = {  # level -> (real next target, real seconds to it, predicted target, predicted seconds)
    "site": ("next_site", "next_in_s", "pred_site", "pred_in_s"),
    "edge": ("next_edge", "next_edge_in_s", "pred_edge", "pred_edge_in_s"),
}


# --- edge servers ----------------------------------------------------------------------------------------------
def load_edge_map(path=None) -> dict:
    """site_id -> edge_id from a CSV with columns site_id, edge_id (the --edge-map of make_site_labels.py).
    None: an empty map, i.e. one edge server per site (E-<site>)."""
    if path is None:
        return {}
    m = pd.read_csv(path, dtype=str)
    if not {"site_id", "edge_id"} <= set(m.columns):
        raise ValueError(f"{path}: needs columns site_id, edge_id")
    return dict(zip(m.site_id, m.edge_id))


def edge_of(site, edge_map: dict):
    """Edge server of a site; sites not in the map get their own (E-<site>). None / NaN stays None."""
    if site is None or (isinstance(site, float) and np.isnan(site)):
        return None
    return edge_map.get(site, f"E-{site}")


# --- truth -----------------------------------------------------------------------------------------------------
def trips_file_for(labels_path) -> Path:
    """site_labels{tag}{_a3}.csv -> site_labels_trips{tag}{_a3}.csv (the files make_site_labels.py writes)."""
    p = Path(labels_path)
    if not p.name.startswith("site_labels"):
        raise ValueError(f"{p.name}: expected a site_labels*.csv file; give the trips file explicitly")
    return p.with_name(p.name.replace("site_labels", "site_labels_trips", 1))


def load_labels(labels_path, trips_path=None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The two label files (data.md §9): one row per site change, one row per trip."""
    labels = pd.read_csv(labels_path, dtype={"from_site": str, "to_site": str})
    trips = pd.read_csv(trips_path or trips_file_for(labels_path), dtype={"first_site": str})
    return labels, trips


def truth_table(labels: pd.DataFrame, trips: pd.DataFrame, moves: str = "real",
                edge_map: dict | None = None) -> pd.DataFrame:
    """One row per second of every trip (t_trip_s = 0 … duration_s − 1): current site and edge, the next site change
    and the next edge change, and the seconds until each.

    moves="real": only real moves count (site visits under 10 s ignored, column `real`), the answer key.
    moves="all":  every site change, including ping-pong (as EXP-005 scored the road graph)."""
    if moves not in ("real", "all"):
        raise ValueError("moves must be 'real' or 'all'")
    edge_map = edge_map or {}
    ev = labels if moves == "all" else labels[labels.real == 1]
    ev = {k: g.sort_values("t_trip_s") for k, g in ev.groupby("trip_id")}
    out = []
    for tr in trips.itertuples(index=False):
        n = int(tr.duration_s)
        t = np.arange(n)
        g = ev.get(tr.trip_id)
        times = g.t_trip_s.to_numpy(dtype=int) if g is not None else np.array([], dtype=int)
        to = g.to_site.to_numpy(dtype=object) if g is not None else np.array([], dtype=object)
        sites = np.concatenate([[tr.first_site], to])            # site before the first change, then after each
        k = np.searchsorted(times, t, side="right")               # changes at or before t
        cur = sites[k]
        nxt_t = np.append(times, -1)[k].astype(float)
        nxt_t[k >= len(times)] = np.nan
        nxt_site = np.append(to, None)[k]
        # edge changes: changes whose edge differs from the edge before them
        edges = np.array([edge_of(s, edge_map) for s in sites], dtype=object)
        is_mig = edges[1:] != edges[:-1]
        mt, me = times[is_mig], edges[1:][is_mig]
        km = np.searchsorted(mt, t, side="right")
        nxt_et = np.append(mt, -1)[km].astype(float)
        nxt_et[km >= len(mt)] = np.nan
        out.append(pd.DataFrame({
            "trip_id": tr.trip_id, "traffic": tr.traffic, "seed": tr.seed, "t_trip_s": t,
            "cur_site": cur, "next_site": nxt_site, "next_in_s": nxt_t - t,
            "cur_edge": edges[k], "next_edge": np.append(me, None)[km], "next_edge_in_s": nxt_et - t,
        }))
    return pd.concat(out, ignore_index=True)


# --- predictions -----------------------------------------------------------------------------------------------
def prepare(pred: pd.DataFrame, truth: pd.DataFrame, edge_map: dict | None = None,
            min_prob: float = 0.0) -> pd.DataFrame:
    """Join predictions to the truth on (trip_id, t_trip_s). Only trips that appear in the predictions are scored;
    inside them, seconds without a prediction row count as "no change expected". Rows with prob < min_prob are
    dropped as predictions (only when a prob column is given)."""
    missing = [c for c in PRED_COLS if c not in pred.columns]
    if missing:
        raise ValueError(f"predictions need columns {PRED_COLS}; missing {missing}")
    unknown = set(pred.trip_id) - set(truth.trip_id)
    if unknown:
        raise ValueError(f"{len(unknown)} trips in the predictions are not in the labels, e.g. {sorted(unknown)[:3]}")
    p = pred.copy()
    p["t_trip_s"] = p.t_trip_s.round().astype(int)
    if p.duplicated(["trip_id", "t_trip_s"]).any():
        raise ValueError("predictions have more than one row for the same trip and second")
    p["pred_site"] = p.pred_site.astype(object).where(p.pred_site.notna(), None)
    if "prob" in p.columns and min_prob > 0:
        low = p.prob < min_prob
        p.loc[low, "pred_site"], p.loc[low, "pred_in_s"] = None, np.nan
        if "pred_edge" in p.columns:                              # the predictor's own edge columns too
            p["pred_edge"] = p.pred_edge.astype(object)
            p.loc[low, "pred_edge"] = None
        if "pred_edge_in_s" in p.columns:
            p.loc[low, "pred_edge_in_s"] = np.nan
    keep = PRED_COLS + [c for c in ("prob", "pred_edge", "pred_edge_in_s") if c in p.columns]
    truth = truth[truth.trip_id.isin(set(p.trip_id))]
    df = truth.merge(p[keep], on=["trip_id", "t_trip_s"], how="left", validate="one_to_one")
    df["pred_in_s"] = df.pred_in_s.astype(float)
    df.loc[df.pred_site.isna(), "pred_in_s"] = np.nan
    if "pred_edge" not in df.columns:
        edge_map = edge_map or {}
        pe = np.array([edge_of(s, edge_map) for s in df.pred_site], dtype=object)
        same = pe == df.cur_edge.to_numpy(dtype=object)           # a move inside the edge group: not a migration
        df["pred_edge"] = np.where(same, None, pe)
        df["pred_edge_in_s"] = np.where(same | df.pred_site.isna(), np.nan, df.pred_in_s)
    return df


# --- scores ----------------------------------------------------------------------------------------------------
def events(df: pd.DataFrame, level: str = "site", horizon_s: float = 60.0) -> pd.DataFrame:
    """One row per real change (of the level): trip, time, target, and the lead (seconds of right warning)."""
    real, real_in, pred, pred_in = LEVELS[level]
    d = df[df[real_in].notna()]
    ok = (d[pred_in] <= horizon_s) & (d[pred] == d[real])
    d = d.assign(ok=ok.to_numpy(), change_t=(d.t_trip_s + d[real_in]).astype(int))
    rows = []
    for (trip, ct), g in d.groupby(["trip_id", "change_t"], sort=False):
        g = g.sort_values("t_trip_s")
        flags = g.ok.to_numpy()[g[real_in].to_numpy() <= horizon_s]
        lead = 0
        for f in flags[::-1]:                                     # unbroken run ending one second before the change
            if not f:
                break
            lead += 1
        rows.append((trip, g.traffic.iat[0], g.seed.iat[0], ct, g[real].iat[0], lead))
    return pd.DataFrame(rows, columns=["trip_id", "traffic", "seed", "change_t", "to", "lead_s"])


def score(df: pd.DataFrame, level: str = "site", horizon_s: float = 60.0, lead_s: float = 15.0) -> dict:
    """The scores of one level on prepared rows (prepare()). Shares are 0–1; NaN when there is nothing to count."""
    real, real_in, pred, pred_in = LEVELS[level]
    due = df[real_in] <= horizon_s
    alarm = df[pred_in] <= horizon_s
    seen = due & alarm
    quiet = ~(df[real_in] <= 2 * horizon_s)
    s = df[seen]
    err = (s[pred_in] - s[real_in]).abs()
    ev = events(df, level, horizon_s)

    def share(a, b):
        return a / b if b else np.nan
    return {
        "level": level, "rows": len(df), "changes": len(ev),
        "seen": share(seen.sum(), due.sum()),
        "right": share((s[pred] == s[real]).sum(), len(s)),
        "time_err_median_s": err.median() if len(err) else np.nan,
        "time_err_p90_s": err.quantile(0.9) if len(err) else np.nan,
        "false_alarm": share((alarm & quiet).sum(), quiet.sum()),
        "missed": share((ev.lead_s == 0).sum(), len(ev)),
        "lead_median_s": ev.lead_s.median() if len(ev) else np.nan,
        f"lead_ge_{lead_s:g}s": share((ev.lead_s >= lead_s).sum(), len(ev)),
    }


def score_by(df: pd.DataFrame, by: list[str] | None = None, horizon_s: float = 60.0,
             lead_s: float = 15.0) -> pd.DataFrame:
    """Scores for both levels, in total and per group (e.g. by=["traffic"] or ["trip_id"])."""
    rows = []
    for level in LEVELS:
        rows.append({"group": "all", **score(df, level, horizon_s, lead_s)})
        for key, g in (df.groupby(by) if by else []):
            key = key if isinstance(key, tuple) else (key,)
            rows.append({"group": " ".join(map(str, key)), **score(g, level, horizon_s, lead_s)})
    return pd.DataFrame(rows)


# --- train / test split ----------------------------------------------------------------------------------------
def seed_folds(trips: pd.DataFrame):
    """Hold out whole seeds: for each seed, (seed, train trip_ids, test trip_ids). A held-out seed is held out for
    every traffic level together, because peak and off-peak can share seeds (and so routes). Any number of seeds."""
    for seed in sorted(trips.seed.unique()):
        test = trips.seed == seed
        yield seed, list(trips.trip_id[~test]), list(trips.trip_id[test])
