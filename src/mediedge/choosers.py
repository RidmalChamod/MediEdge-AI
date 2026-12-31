"""Simple methods that choose the server the AI runs on (Phase 4 task 5, #106). LinUCB has to beat them.

Every method is a chooser of the test runner (runner.play): it sees one second (runner.Seen) and names a server. The
AI's own server = a decision to stay; None = nothing to decide.

    always_move   follow the ambulance (runner.always_move)
    never_move    stay on the first server
    SkipShort     always move, but not to an area the ambulance leaves again soon (rule of v3, margin of 0020)
    SignalLoad    B5: the server with the best mix of signal and load, among all servers with a tower the ambulance
                  receives. Does not know the route; decides every second
    FixedMix      B6: fixed weights for load, route and signal. Has the three choices of LinUCB (options) and decides
                  once per predicted move (DecideOnce), as LinUCB will. Extra version: the response time instead of the
                  load (0019), the same input as LinUCB

B5 and B6 have weights: to be tuned on the training seeds only (0017), with the scores of 0019 (#105). Until then the
values in configs/choosers.json are only candidates. Make a new chooser for every trip: DecideOnce has a memory.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from mediedge.config import REPO_ROOT
from mediedge.coverage import min_dwell
from mediedge.edge_servers import response_ms
from mediedge.preparations import MIN_PROB
from mediedge.runner import Seen, predicted
from mediedge.scoring import edge_of

CONFIG_FILE = REPO_ROOT / "configs" / "choosers.json"


def load_config(path: Path | str = CONFIG_FILE) -> dict:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    cfg = {k: v for k, v in raw.items() if not k.startswith("_")}
    missing = {"margin_s", "floor_s", "min_sinr_db", "b5_load_db", "b6_move", "b6_route", "b6_signal", "response_cap_ms",
               "main_case"} - set(cfg)
    if missing:
        raise ValueError(f"{path}: missing {sorted(missing)}")
    if any(not cfg[k] or min(cfg[k]) < 0 for k in ("b5_load_db", "b6_move", "b6_route", "b6_signal")):
        raise ValueError(f"{path}: every weight needs candidates of 0 or more")
    return cfg


def server_signals(sinr: pd.DataFrame, cell_sites: dict, edge_map: dict) -> pd.DataFrame:
    """Seconds x servers: the strongest tower of every server (SINR in dB). sinr: index = second, columns = cells. A
    missing beacon keeps the cell's last value, as in B2."""
    edges = [edge_of(cell_sites[c], edge_map) for c in sinr.columns]
    return sinr.ffill().T.groupby(edges).max().T


# --- simple rules ----------------------------------------------------------------------------------------------
def never_move(s: Seen) -> str:
    return s.ai_edge


class SkipShort:
    """Always move, but only to an area in which the ambulance stays at least min_stay_s. In an area without the AI,
    the stay left there is the time to the next area. A preparation that has started is not given up because the time
    left gets shorter."""

    def __init__(self, prep_s: float, margin_s: float, floor_s: float):
        self.min_stay_s = min_dwell(prep_s, margin_s, floor_s)

    def __call__(self, s: Seen) -> str | None:
        if s.ai_edge != s.cur_edge:
            sure = s.next_edge is not None and s.prob >= MIN_PROB
            left = s.next_in_s if sure else np.inf
            if s.prep_edge == s.cur_edge or left >= self.min_stay_s:
                return s.cur_edge
        if not predicted(s):
            return None
        short = s.stay_s < self.min_stay_s and not s.stay_open            # no forecast (NaN): not short
        return s.ai_edge if short and s.prep_edge != s.next_edge else s.next_edge


class SignalLoad:
    """B5. The lowest cost wins: dB below the strongest server + load_db x load. load_db = how many dB of signal a
    free server is worth against a full one."""

    def __init__(self, load_db: float, min_sinr_db: float):
        self.load_db, self.min_sinr_db = load_db, min_sinr_db

    def __call__(self, s: Seen) -> str:
        ok = {e: x for e, x in s.signal.items() if x >= self.min_sinr_db and (e == s.ai_edge or s.free.get(e, True))}
        if not ok:
            return s.ai_edge
        best = max(ok.values())
        return min(sorted(ok), key=lambda e: best - ok[e] + self.load_db * s.load.get(e, 0.0))


# --- the three choices of LinUCB (0019) ------------------------------------------------------------------------
def options(s: Seen, move: str, near: dict[str, list[str]]) -> dict[str, str]:
    """What can be chosen when the ambulance goes to the area of `move`: stay, next, and the free neighbour of that area
    with the lowest load. Servers that are down or full are left out; staying is always possible."""
    out = {"stay": s.ai_edge}
    if move != s.ai_edge and s.free.get(move, True):
        out["next"] = move
    free = [e for e in near[move] if e not in (s.ai_edge, move) and s.free.get(e, True)]
    if free:
        out["neighbour"] = min(sorted(free), key=lambda e: s.load.get(e, 0.0))
    return out


class DecideOnce:
    """Asks decide(seen, move) once per move of the ambulance, and keeps the answer until the AI is there.

    A move is the next area that is predicted, or the area the ambulance has entered without a decision (a missed
    move). It is decided again when the prediction names another area not decided yet, or when the chosen server is down
    or full and its preparation has not started (after the start, the runner cancels by its own rules). A decision to stay
    is kept until the next move, also when the AI's own server gets full: staying has no preparation.

    late: the answer of this second is for the area the ambulance is already in, so the runner switches as soon as the
    chosen server is ready."""

    def __init__(self, decide):
        self.decide = decide
        self.done: dict[str, str] = {}                        # area -> the server chosen for it
        self.cur = self.ai = None
        self.handled = True                                   # the current area has had its decision
        self.late = False

    def __call__(self, s: Seen) -> str | None:
        if s.ai_edge != self.ai:                              # the AI has moved: old decisions no longer count
            self.done, self.handled, self.ai = {}, True, s.ai_edge
        if s.cur_edge != self.cur:
            self.done = {k: v for k, v in self.done.items() if k == s.cur_edge}
            self.handled = s.cur_edge in self.done or s.ai_edge == s.cur_edge
            self.cur = s.cur_edge
        self.late = not self.handled or self.done.get(s.cur_edge, s.ai_edge) != s.ai_edge
        if self.late:
            self.handled = True
            return self._keep(s, s.cur_edge)                  # finish this move before the next one
        return self._keep(s, s.next_edge) if predicted(s) else None

    def _keep(self, s: Seen, move: str) -> str:
        chosen = self.done.get(move)
        if chosen is None or (chosen not in (s.ai_edge, s.prep_edge) and not s.free.get(chosen, True)):
            chosen = self.done[move] = self.decide(s, move)
        return chosen


class FixedMix(DecideOnce):
    """B6. The lowest cost wins: load + move (if the AI has to move) + route x server areas between the server and the
    ambulance's next area + signal x dB below the strongest server. The weights are in units of load (1 = 100 %).

    response: (AI ms, ms per server area, cap in ms) = use the expected response time in the next area / cap instead of
    the load, so 1 = the cap."""

    def __init__(self, move: float, route: float, signal: float, near: dict, areas: dict, response=None):
        super().__init__(self.best)
        self.w, self.near, self.areas, self.response = (move, route, signal), near, areas, response

    def best(self, s: Seen, move: str) -> str:
        w_move, w_route, w_signal = self.w
        top = max(s.signal.values(), default=0.0)

        def busy(e):
            load = s.load.get(e, 0.0)
            if self.response is None:
                return load
            ai_ms, area_ms, cap_ms = self.response
            return min(float(response_ms(ai_ms, load, self.areas[e, move] * area_ms)), cap_ms) / cap_ms

        def cost(e):
            return (busy(e) + w_move * (e != s.ai_edge) + w_route * self.areas[e, move]
                    + w_signal * (top - s.signal.get(e, top)))
        return min(options(s, move, self.near).values(), key=cost)      # a tie: stay, then next
