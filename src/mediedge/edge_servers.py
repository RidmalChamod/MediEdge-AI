"""Simulated edge servers: load per second, neighbours, extra delay and AI response time (Phase 4 task 2, #94).

Rules and values: decision 0019; numbers in configs/edge_servers.json. Nothing here is measured.

- Load: every server gets its own average, drawn from load_means, for each trip and repeat. Every second the load takes
  a random step and is pulled back to that average (standard deviation load_std, memory load_memory_s). The value is
  then kept between 0 and load_max; at load_max the server is full.
- The loads are not stored. They are made again from the seed: the same seed, trip, repeat and server give the same
  loads, whatever the other servers, the trip length or the AI speed are.
- Neighbours: servers with sites next to each other. Extra delay = areas between two servers x the delay per area.
- Response time (average) = AI time on a free server / (1 - load) + extra delay.

    from mediedge import edge_servers as es
    cfg = es.load_config()
    near = es.neighbours(sites, edge_map, cfg["neighbour_m"])
    state = es.server_state("offpeak-s1-amb01", repeat=1, seconds=232, edges=sorted(near), cfg=cfg)
"""
from __future__ import annotations

import json
import zlib
from collections import deque
from pathlib import Path

import numpy as np
import pandas as pd

from mediedge.config import REPO_ROOT
from mediedge.scoring import edge_of

CONFIG_FILE = REPO_ROOT / "configs" / "edge_servers.json"


def load_config(path: Path | str = CONFIG_FILE) -> dict:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    cfg = {k: v for k, v in raw.items() if not k.startswith("_")}
    need = {"seed", "repeats", "load_means", "load_std", "load_memory_s", "load_max", "neighbour_m",
            "rtt_per_area_ms", "ai_ms", "limit_ms"}
    missing = need - set(cfg)
    if missing:
        raise ValueError(f"{path}: missing {sorted(missing)}")
    if not 0 < cfg["load_max"] < 1:
        raise ValueError(f"{path}: load_max must be between 0 and 1 (1 would give an endless response time)")
    if not cfg["load_means"] or not all(0 <= m <= cfg["load_max"] for m in cfg["load_means"]):
        raise ValueError(f"{path}: load_means must be between 0 and load_max")
    if cfg["load_std"] < 0 or cfg["load_memory_s"] <= 0 or cfg["repeats"] < 1:
        raise ValueError(f"{path}: load_std must be 0 or more, load_memory_s above 0, repeats 1 or more")
    return cfg


# --- neighbours and extra delay --------------------------------------------------------------------------------
def neighbours(sites: pd.DataFrame, edge_map: dict, reach_m: float) -> dict[str, list[str]]:
    """Edge server -> its neighbours. sites: site_id, utm_x, utm_y (rows per cell are fine)."""
    s = sites.drop_duplicates("site_id")
    xy = s[["utm_x", "utm_y"]].to_numpy(dtype=float)
    edges = [edge_of(x, edge_map) for x in s.site_id]
    near = np.hypot(*(xy[:, None] - xy[None]).transpose(2, 0, 1)) < reach_m
    out = {e: set() for e in edges}
    for i, j in zip(*np.nonzero(near)):
        if edges[i] != edges[j]:
            out[edges[i]].add(edges[j])
    return {e: sorted(out[e]) for e in sorted(out)}


def areas_between(near: dict[str, list[str]]) -> pd.DataFrame:
    """Number of server areas between every two servers (0 = the same one): the shortest way over neighbours."""
    rows = []
    for a in near:
        dist, todo = {a: 0}, deque([a])
        while todo:
            x = todo.popleft()
            for y in near[x]:
                if y not in dist:
                    dist[y] = dist[x] + 1
                    todo.append(y)
        cut_off = set(near) - set(dist)
        if cut_off:
            raise ValueError(f"no way over neighbours from {a} to {sorted(cut_off)}: check neighbour_m")
        rows += [(a, b, dist[b]) for b in near]
    return pd.DataFrame(rows, columns=["from_edge", "to_edge", "areas"])


def delay_table(near: dict[str, list[str]], rtt_per_area_ms: float) -> pd.DataFrame:
    """The shared table "Server delay": from_edge, to_edge, rtt_ms."""
    t = areas_between(near)
    return t.assign(rtt_ms=t.areas * float(rtt_per_area_ms))[["from_edge", "to_edge", "rtt_ms"]]


# --- load ------------------------------------------------------------------------------------------------------
def server_load(trip_id: str, repeat: int, edge_id: str, seconds: int, cfg: dict) -> tuple[float, np.ndarray]:
    """(average, load for the seconds 0 ... seconds - 1) of one server in one repeat of one trip."""
    rng = np.random.default_rng([cfg["seed"], repeat, zlib.crc32(trip_id.encode()), zlib.crc32(edge_id.encode())])
    mean = float(rng.choice(cfg["load_means"]))
    noise = rng.standard_normal(seconds)
    keep = np.exp(-1.0 / cfg["load_memory_s"])
    step = np.sqrt(1.0 - keep ** 2)                       # keeps the standard deviation at load_std
    x = np.empty(seconds)
    v = 0.0
    for i, z in enumerate(noise):
        v = z if i == 0 else keep * v + step * z          # second 0 already has the full spread
        x[i] = v
    return mean, np.clip(mean + cfg["load_std"] * x, 0.0, cfg["load_max"])


def server_state(trip_id: str, repeat: int, seconds: int, edges: list[str], cfg: dict, down=()) -> pd.DataFrame:
    """The shared table "Server state" for one repeat of one trip: one row per second and server. down: servers that
    are off for the whole trip (0019: they cannot be chosen)."""
    unknown = set(down) - set(edges)
    if unknown:
        raise ValueError(f"down: unknown servers {sorted(unknown)}")
    parts = []
    for e in edges:
        mean, load = server_load(trip_id, repeat, e, seconds, cfg)
        parts.append(pd.DataFrame({"trip_id": trip_id, "repeat": repeat, "t_trip_s": np.arange(seconds), "edge_id": e,
                                   "load": load, "up": e not in down, "free_gpu_gb": np.nan, "load_mean": mean}))
    out = pd.concat(parts, ignore_index=True)
    return out.sort_values(["t_trip_s", "edge_id"], ignore_index=True)


def can_be_chosen(state: pd.DataFrame, cfg: dict) -> pd.Series:
    """True where a server is up and not full."""
    return state.up.astype(bool) & (state.load < cfg["load_max"])


# --- response time ---------------------------------------------------------------------------------------------
def response_ms(ai_ms, load, rtt_ms=0.0):
    """Average response time in ms: AI time on a free server / (1 - load) + extra delay."""
    return ai_ms / (1.0 - np.asarray(load, dtype=float)) + rtt_ms


def response_p95_ms(ai_ms, load, rtt_ms=0.0):
    """95th percentile in the same queueing model with random (exponential) answer times: about 3 x the average."""
    return -np.log(0.05) * ai_ms / (1.0 - np.asarray(load, dtype=float)) + rtt_ms
