"""Metrics of decision 0017, measured on migrations: interruption time, wasted preparations, accuracy, missed
migrations and lead time (Phase 2 task 5, #67). Works on the rows of scoring.prepare(), so for any predictor.

When a prediction counts as a preparation (0017):
- it starts the first second a different edge server is predicted within the horizon (60 s); if the method gives a
  probability, only at 0.60 or higher;
- repeated predictions of the same edge server are one preparation, as long as the gap between them is not longer
  than the horizon (after that the first one was already wasted, and a new one starts);
- it is used if the ambulance moves to that edge server, and wasted if that has not happened 60 s after the last
  second it was predicted (or when the trip ends).

Per migration: lead = second of the change - second the preparation started (0 if none);
interruption = max(0, preparation time - lead) + switch time. The preparation and switch times are not measured yet
(decision 0007): the preparation times are test values, and the switch time (default 0) adds the same constant to
every method.

    from mediedge.preparations import preparations, summary
    preps, migs = preparations(prepare(pred, truth, edge_map))
    summary(preps, migs, n_trips)
"""
from __future__ import annotations

import numpy as np
import pandas as pd

HORIZON_S = 60.0
MIN_PROB = 0.60
PREP_TIMES_S = (5, 10, 20, 30)


def preparations(df: pd.DataFrame, horizon_s: float = HORIZON_S,
                 min_prob: float = MIN_PROB) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(preparations, migrations) of prepared rows. preparations: trip_id, edge, start, last, used.
    migrations: trip_id, traffic, seed, change_t, to, prepared, lead_s."""
    preps, migs = [], []
    for trip, g in df.groupby("trip_id", sort=False):
        g = g.sort_values("t_trip_s")
        t = g.t_trip_s.to_numpy()
        want = (g.pred_edge.notna() & (g.pred_edge != g.cur_edge) & (g.pred_edge_in_s <= horizon_s)).to_numpy()
        if "prob" in g.columns:
            want = want & (g.prob >= min_prob).to_numpy()
        due = g[g.next_edge_in_s.notna()]
        changes = dict(zip((due.t_trip_s + due.next_edge_in_s).astype(int), due.next_edge))   # second -> new edge
        traffic, seed = g.traffic.iat[0], g.seed.iat[0]
        live: dict = {}                                            # edge -> [start, last]

        def close(edge, used):
            start, last = live.pop(edge)
            preps.append((trip, traffic, seed, edge, start, last, used))

        for sec, w, edge in zip(t, want, g.pred_edge.to_numpy(dtype=object)):
            for e in [e for e, (_, last) in live.items() if sec - last > horizon_s]:
                close(e, False)
            if sec in changes:                                     # the ambulance is on the new edge from here on
                to = changes[sec]
                ready = to in live
                migs.append((trip, traffic, seed, int(sec), to, ready, int(sec - live[to][0]) if ready else 0))
                if ready:
                    close(to, True)
            if w:
                live.setdefault(edge, [sec, sec])[1] = sec
        for e in list(live):
            close(e, False)
    return (pd.DataFrame(preps, columns=["trip_id", "traffic", "seed", "edge", "start", "last", "used"]),
            pd.DataFrame(migs, columns=["trip_id", "traffic", "seed", "change_t", "to", "prepared", "lead_s"]))


def summary(preps: pd.DataFrame, migs: pd.DataFrame, n_trips: int, prep_times_s=PREP_TIMES_S,
            switch_s: float = 0.0) -> dict:
    """The five metrics. Shares are 0-1, NaN when there is nothing to count. n_trips includes trips without a
    migration. `accuracy` = 1 - `missed` here, because every prediction is prepared (0017)."""
    n, p = len(migs), len(preps)
    ready = int(migs.prepared.sum()) if n else 0
    out = {"migrations": n, "preparations": p,
           "wasted": 1 - int(preps.used.sum()) / p if p else np.nan,
           "accuracy": ready / n if n else np.nan, "missed": 1 - ready / n if n else np.nan,
           "lead_median_s": migs.lead_s.median() if n else np.nan}
    for T in prep_times_s:
        out[f"interruption_{T:g}s"] = (np.maximum(0, T - migs.lead_s).sum() + n * switch_s) / n_trips
    return out


def f1(preps: pd.DataFrame, migs: pd.DataFrame) -> float:
    """One number to tune on: harmonic mean of the used share of the preparations and the prepared share of the
    migrations (0017: waste and interruption always together). 0 when nothing was used."""
    used = int(preps.used.sum()) if len(preps) else 0
    return 2 * used / (len(preps) + len(migs)) if used else 0.0
