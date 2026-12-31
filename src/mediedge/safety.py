"""Safety check, cancel rule and backup server for a preparation (Phase 5 task 5, #114, decision 0020), and the server
failures they are tested with.

    check_plan     may the preparation of this server start? "" or the reason why not
    CancelRule     must the running preparation stop? None or the reason
    backup_server  the server to prepare when the one the AI runs on is down

A server that is missing in `up` or `free` counts as up and free, as in the test runner. Values: configs/safety.json.
The full order of the backup plan (stay, the server being prepared, another server) is in engine.py.
"""
from __future__ import annotations

import json
import zlib
from pathlib import Path

import numpy as np
import pandas as pd

from mediedge.config import REPO_ROOT
from mediedge.edge_servers import response_ms
from mediedge.preparations import HORIZON_S

CONFIG_FILE = REPO_ROOT / "configs" / "safety.json"
FAILURES = ("current", "target")


def load_config(path: Path | str = CONFIG_FILE) -> dict:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    cfg = {k: v for k, v in raw.items() if not k.startswith("_")}
    missing = {"limit_rule", "ai_ms", "rtt_per_area_ms", "need_gpu_gb"} - set(cfg)
    if missing:
        raise ValueError(f"{path}: missing {sorted(missing)}")
    if cfg["ai_ms"] <= 0 or cfg["rtt_per_area_ms"] < 0:
        raise ValueError(f"{path}: ai_ms must be above 0, rtt_per_area_ms 0 or more")
    return cfg


# --- safety check ----------------------------------------------------------------------------------------------
def check_plan(target: str, current: str, area: str, load: dict, up: dict, free: dict, areas: dict, limit_ms: float,
               cfg: dict, preparing: str | None = None, free_gpu_gb: dict | None = None) -> str:
    """"" = the preparation may start, else the reason: still_preparing, unknown_server, target_down, target_full,
    no_gpu_memory or over_limit. area: where the ambulance is when the AI has moved (the response time counts from
    there). areas: {(from, to): server areas between them} (edge_servers.areas_between), all known servers."""
    if preparing is not None:
        return "still_preparing"
    if (target, target) not in areas:
        return "unknown_server"
    if not up.get(target, True):
        return "target_down"
    if not free.get(target, True):
        return "target_full"
    if cfg["need_gpu_gb"] is not None and (free_gpu_gb or {}).get(target, 0.0) < cfg["need_gpu_gb"]:
        return "no_gpu_memory"
    if cfg["limit_rule"] and up.get(current, True):
        new, old = (response_ms(cfg["ai_ms"], load.get(e, 0.0), areas[e, area] * cfg["rtt_per_area_ms"])
                    for e in (target, current))
        if new > limit_ms >= old:
            return "over_limit"
    return ""


# --- cancel rule -----------------------------------------------------------------------------------------------
class CancelRule:
    """Counts the seconds of one preparation. Call step once per second; make a new one for every preparation."""

    def __init__(self, cancel_after_s: int, full_after_s: int, silent_after_s: float = HORIZON_S):
        self.cancel_after_s, self.full_after_s, self.silent_after_s = cancel_after_s, full_after_s, silent_after_s
        self.other = self.silent = self.full = 0              # seconds in a row

    def step(self, prep: str, choice: str | None, no_view: bool, cur_edge: str, up: dict, free: dict,
             needed: bool = False, late: bool = False) -> str | None:
        """choice: the chosen server, None = stay. no_view: nothing chosen and nothing predicted; that is not a changed
        choice. needed: the AI's own server is down, so only the state of the prepared server counts. late: the choice is
        for a move that has already happened, so waiting cannot help."""
        is_up = up.get(prep, True)
        self.full = self.full + 1 if is_up and not free.get(prep, True) else 0
        self.other = self.other + 1 if choice != prep and not no_view else 0
        self.silent = self.silent + 1 if no_view else 0
        if not is_up:
            return "target_down"
        if self.full >= self.full_after_s:
            return "target_full"
        if needed:
            return None
        if choice is not None and choice != prep and (choice == cur_edge or late):
            return "already_elsewhere"
        if self.other >= self.cancel_after_s:
            return "choice_changed"
        if self.silent > self.silent_after_s:
            return "not_predicted"
        return None


# --- backup server ---------------------------------------------------------------------------------------------
def backup_server(current: str, area: str, near: dict[str, list[str]], load: dict, free: dict) -> str | None:
    """The free server with the lowest load among the server of the ambulance's area and its neighbours, or None."""
    ok = [e for e in (area, *near.get(area, [])) if e != current and free.get(e, True)]
    return min(ok, key=lambda e: load.get(e, 0.0)) if ok else None


# --- failures (test cases) -------------------------------------------------------------------------------------
def draw_failure(trip: pd.DataFrame, repeat: int, which: str, seed: int) -> tuple[str, int] | None:
    """(server, second) of the one server that fails in this trip and repeat. It comes from the real movement of the
    ambulance (cur_edge), not from a method, so every method meets the same failure.

    current: at a random second, the server of the ambulance's area.
    target:  the server of a random real move, at a random second of the 60 s before it. None without a move."""
    if which not in FAILURES:
        raise ValueError(f"which must be one of {FAILURES}")
    g = trip.sort_values("t_trip_s")
    t, cur = g.t_trip_s.to_numpy(dtype=int), g.cur_edge.to_numpy(dtype=object)
    rng = np.random.default_rng([seed, repeat, FAILURES.index(which), zlib.crc32(str(g.trip_id.iat[0]).encode())])
    if which == "current":
        i = int(rng.integers(len(t)))
        return cur[i], int(t[i])
    moves = np.flatnonzero(cur[1:] != cur[:-1]) + 1
    if not len(moves):
        return None
    i = int(rng.choice(moves))
    return cur[i], max(int(t[0]), int(t[i]) - int(rng.integers(1, int(HORIZON_S) + 1)))


def with_failure(state: pd.DataFrame, edge: str, second: int) -> pd.DataFrame:
    """The server state (edge_servers.server_state) with one server down from this second to the end of the trip."""
    out = state.copy()
    out.loc[(out.edge_id == edge) & (out.t_trip_s >= second), "up"] = False
    return out
