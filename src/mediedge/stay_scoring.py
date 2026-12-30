"""Scoring with "stay": where the AI runs, scored with the four measures of decision 0019 (Phase 4 task 4, #105).

Reads the log of the test runner (src/mediedge/runner.py, one row per second of every trip and repeat) and gives, in
this order and always separately (0019):

1. interruption      seconds the AI is not running
2. time over limit   seconds the AI runs with an average response time over the limit (100 ms)
3. wasted            preparations the AI did not move to (cancelled, or still open when the trip ends)
4. moves             how often the AI changes server

Extra: the 95th percentile response time (0019), over every answer while the AI runs.

Staying is not a missed move: from Phase 4 on a move is a change of the AI's server, not of the ambulance's area. If
the AI stays on a server far from the ambulance, it shows up in measure 2 (extra delay), not as a mistake.

Interruption is split by its cause (review of #103):
- switch: the switch time of a move (switch_s seconds from the switch);
- full:   the server the AI should move to is full or down (case "AI stops"), or ready but cannot take the AI;
- late:   the preparation was not ready in time (case "AI stops").
In the main case ("AI keeps running") only the switch time remains.

Response time per second (edge_servers.response_ms): AI time on a free server / (1 - load) + extra delay, where the
extra delay = server areas between the AI and the ambulance x delay per area. The AI speed and the delay per area are
test values: every combination is scored (configs/edge_servers.json, ai_ms and rtt_per_area_ms).

LinUCB's reward uses the same measures with the weights of 0019 (configs/stay_scoring.json): cost().

    from mediedge import stay_scoring as ss
    table = ss.score(log, areas, switch_s=1, ai_ms=[8, 30, 50], rtt_per_area_ms=[5, 10, 20], limit_ms=100)
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from mediedge.config import REPO_ROOT

CONFIG_FILE = REPO_ROOT / "configs" / "stay_scoring.json"
MEASURES = ("interruption_s", "over_limit_s", "wasted", "moves")
LOG_COLS = ("trip_id", "t_trip_s", "cur_edge", "command", "reason", "prep_edge", "prep_state", "ai_edge", "running",
            "load")
FULL_REASONS = ("target_full", "target_down")


def load_config(path: Path | str = CONFIG_FILE) -> dict:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    cfg = {k: v for k, v in raw.items() if not k.startswith("_")}
    for k in ("weights", "weights_check"):
        w = cfg.get(k)
        if not isinstance(w, dict) or set(w) != set(MEASURES) or min(w.values()) < 0:
            raise ValueError(f"{path}: {k} needs a weight of 0 or more for each of {list(MEASURES)}")
    if not 0 < cfg.get("quantile", 0) < 1:
        raise ValueError(f"{path}: quantile must be between 0 and 1")
    return cfg


def run_keys(log: pd.DataFrame) -> list[str]:
    """One run = one trip in one repeat (a log without `repeat` has one repeat)."""
    return ["trip_id", "repeat"] if "repeat" in log.columns else ["trip_id"]


def _check(log: pd.DataFrame) -> None:
    missing = [c for c in LOG_COLS if c not in log.columns]
    if missing:
        raise ValueError(f"the runner log needs columns {list(LOG_COLS)}; missing {missing}")


# --- preparations and moves ------------------------------------------------------------------------------------
def preparations(log: pd.DataFrame) -> pd.DataFrame:
    """One row per preparation: run keys, edge, start, end, used (the AI moved there) and why it ended (switch, the
    cancel reason, or trip_end). The runner has one preparation at a time and one command per second."""
    _check(log)
    keys = run_keys(log)
    rows = []
    for key, g in log.sort_values([*keys, "t_trip_s"]).groupby(keys, sort=False):
        key = key if isinstance(key, tuple) else (key,)
        live = None                                           # [edge, start]
        for t, cmd, why, prep in zip(g.t_trip_s, g.command, g.reason, g.prep_edge):
            if cmd == "start":
                live = [prep, int(t)]
            elif cmd in ("switch", "cancel") and live is not None:
                used = cmd == "switch"
                rows.append((*key, live[0], live[1], int(t), used, "switch" if used else (why or "cancel")))
                live = None
        if live is not None:
            rows.append((*key, live[0], live[1], int(g.t_trip_s.iat[-1]), False, "trip_end"))
    return pd.DataFrame(rows, columns=[*keys, "edge", "start", "end", "used", "why"])


# --- interruption ----------------------------------------------------------------------------------------------
def interruption_cause(log: pd.DataFrame, switch_s: int) -> pd.Series:
    """Per row: "" when the AI runs, else switch / full / late (see the module text). Same index as the log."""
    _check(log)
    if switch_s < 0:
        raise ValueError("switch_s must be 0 or more")
    keys = run_keys(log)
    out = pd.Series("", index=log.index, dtype=object)
    for _, g in log.sort_values([*keys, "t_trip_s"]).groupby(keys, sort=False):
        last_switch = None
        for i, t, cmd, run, why, state in zip(g.index, g.t_trip_s, g.command, g.running, g.reason, g.prep_state):
            if cmd == "switch":
                last_switch = t
            if run:
                continue
            if last_switch is not None and t - last_switch < switch_s:
                out[i] = "switch"
            elif why in FULL_REASONS or state == "ready":
                out[i] = "full"
            else:
                out[i] = "late"
    return out


# --- response time ---------------------------------------------------------------------------------------------
def extra_areas(log: pd.DataFrame, areas: dict) -> np.ndarray:
    """Server areas between the AI and the ambulance, per row. areas: {(from_edge, to_edge): n}
    (edge_servers.areas_between); the same server is 0."""
    try:
        return np.array([0 if a == c else areas[(a, c)] for a, c in zip(log.ai_edge, log.cur_edge)], dtype=float)
    except KeyError as e:
        raise ValueError(f"no distance for the servers {e.args[0]}: other layout or edge map?") from None


def mean_response_ms(ai_ms: float, load, rtt_ms) -> np.ndarray:
    """Average response time (edge_servers.response_ms): ai_ms / (1 - load) + extra delay."""
    return ai_ms / (1.0 - np.asarray(load, dtype=float)) + np.asarray(rtt_ms, dtype=float)


def quantile_ms(ai_ms: float, load, rtt_ms, q: float = 0.95) -> float:
    """The q quantile of every answer over all the given seconds, one answer time drawn per second as in 0019: extra
    delay + a random (exponential) time with average ai_ms / (1 - load). The seconds are mixed with equal weight. For
    a single second (or equal seconds) this is edge_servers.response_p95_ms."""
    load = np.asarray(load, dtype=float).ravel()
    rtt = np.broadcast_to(np.asarray(rtt_ms, dtype=float), load.shape).ravel()
    if load.size == 0:
        return float("nan")
    mean = ai_ms / (1.0 - load)
    lo, hi = float(rtt.min()), float((rtt + mean * -np.log(1 - q)).max())

    def share_below(x):
        return np.where(x >= rtt, 1.0 - np.exp(-(x - rtt) / mean), 0.0).mean()

    for _ in range(60):                                      # bisection: share_below grows with x
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if share_below(mid) < q else (lo, mid)
    return (lo + hi) / 2


# --- the table -------------------------------------------------------------------------------------------------
def score(log: pd.DataFrame, areas: dict, switch_s: int, ai_ms, rtt_per_area_ms, limit_ms: float,
          q: float = 0.95, by: str | None = None) -> pd.DataFrame:
    """The four measures and the extras, per run averaged (per trip and repeat), for every AI speed and delay per
    area. by: a column of the log to also score per group (e.g. "traffic"). Columns: group, ai_ms, rtt_per_area_ms,
    runs, interruption_s, the split (switch / full / late), over_limit_s, over_limit_share (of the time the AI runs),
    wasted, preparations, moves, mean_ms, p95_ms (q quantile)."""
    _check(log)
    log = log.reset_index(drop=True)
    keys = run_keys(log)
    cause = interruption_cause(log, switch_s)
    hops = extra_areas(log, areas)
    preps = preparations(log)
    groups = [("all", log.index)]
    if by is not None:
        groups += [(str(k), g.index) for k, g in log.groupby(by, sort=True)]

    rows = []
    for name, idx in groups:
        d = log.loc[idx]
        runs = d[keys].drop_duplicates()
        n = len(runs)
        p = preps.merge(runs, on=keys) if len(preps) else preps
        on = d.running.astype(bool).to_numpy()
        c = cause.loc[idx]
        base = {"group": name, "runs": n,
                "interruption_s": (~on).sum() / n,
                "interruption_switch_s": (c == "switch").sum() / n,
                "interruption_full_s": (c == "full").sum() / n,
                "interruption_late_s": (c == "late").sum() / n,
                "wasted": int((~p.used).sum()) / n if len(p) else 0.0,
                "preparations": len(p) / n,
                "moves": int((d.command == "switch").sum()) / n}
        for ai in ai_ms:
            for rtt in rtt_per_area_ms:
                load, delay = d.load.to_numpy()[on], hops[idx][on] * rtt
                ms = mean_response_ms(ai, load, delay)
                over = int((ms > limit_ms).sum())
                rows.append({**base, "ai_ms": ai, "rtt_per_area_ms": rtt, "over_limit_s": over / n,
                             "over_limit_share": over / on.sum() if on.any() else np.nan,
                             "mean_ms": ms.mean() if on.any() else np.nan,
                             "p95_ms": quantile_ms(ai, load, delay, q)})
    cols = ["group", "ai_ms", "rtt_per_area_ms", "runs", "interruption_s", "interruption_switch_s",
            "interruption_full_s", "interruption_late_s", "over_limit_s", "over_limit_share", "wasted", "preparations",
            "moves", "mean_ms", "p95_ms"]
    return pd.DataFrame(rows)[cols]


def cost(row, weights: dict) -> float:
    """LinUCB's cost (0019): the weighted sum of the four measures, e.g. weights 10 / 3 / 1 / 0.5. Lower is better.
    row: a mapping with the four MEASURES (a row of score(), or the counts of one decision)."""
    return float(sum(weights[m] * row[m] for m in MEASURES))
