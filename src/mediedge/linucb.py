"""LinUCB chooses the server the AI runs on: stay, next or a free neighbour (Phase 4 task 6, #107, decision 0019).

One small linear model per choice predicts the cost of a decision (0019: 10 / 3 / 1 / 0.5) from what is known at that
second. The choice with the lowest predicted cost wins. While it learns, explore x uncertainty is taken off the cost,
so a choice with few examples is sometimes tried. On the test seeds it is frozen: no learning, no exploring.

    inputs         what a model sees for one choice (INPUTS)
    Scaler         mean 0 and spread 1 on the training seeds, for the inputs and the cost
    Model          the three linear models: predict, choose, learn
    LinUCB         the chooser for the test runner; one per trip and repeat, it keeps its decisions in .decisions
    decision_costs the real cost of every decision, from the log of the runner

A choice that is not possible (no free neighbour, next server full or down) is not offered, and its model does not learn
from that decision (choosers.options). An input that never changes in the training trips, such as the probability of the
road graph (always 1), is left out: its scaled value is 0.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import NamedTuple

import numpy as np
import pandas as pd

from mediedge import stay_scoring as ss
from mediedge.choosers import DecideOnce, options
from mediedge.config import REPO_ROOT
from mediedge.edge_servers import response_ms
from mediedge.preparations import MIN_PROB
from mediedge.runner import Seen

CONFIG_FILE = REPO_ROOT / "configs" / "linucb.json"
CHOICES = ("stay", "next", "neighbour")
INPUTS = ("response_ms", "needed_in_s", "needed_missing", "stay_s", "stay_missing", "prob", "signal_db")
KEYS = ["trip_id", "repeat", "t_trip_s"]


def load_config(path: Path | str = CONFIG_FILE) -> dict:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    cfg = {k: v for k, v in raw.items() if not k.startswith("_")}
    missing = {"explore", "explore_check", "ridge", "orders", "seed", "time_cap_s", "signal_s"} - set(cfg)
    if missing:
        raise ValueError(f"{path}: missing {sorted(missing)}")
    if not cfg["explore"] or min(cfg["explore"]) < 0 or cfg["ridge"] <= 0 or cfg["orders"] < 1 or cfg["signal_s"] < 1:
        raise ValueError(f"{path}: explore 0 or more, ridge above 0, orders and signal_s 1 or more")
    return cfg


# --- inputs ----------------------------------------------------------------------------------------------------
class Context(NamedTuple):
    """What stays the same for all trips."""
    near: dict                          # edge_servers.neighbours
    areas: dict                         # (from, to) -> server areas between them
    ai_ms: float
    rtt_per_area_ms: float
    response_cap_ms: float
    time_cap_s: float


def serving_signal(sinr: pd.DataFrame, serving: pd.Series, seconds: int) -> pd.Series:
    """Second -> SINR of the A3 serving cell, average of the last `seconds` seconds (fewer at the start of a trip).
    sinr: seconds x cells; serving: second -> cell. A missing beacon is not counted; NaN if there was none."""
    x = sinr.reindex(serving.index)
    now = pd.Series([x.at[t, c] if c in x.columns else np.nan for t, c in serving.items()], index=serving.index, dtype=float)
    return now.rolling(seconds, min_periods=1).mean()


def _time(value: float, known: bool, cap: float) -> tuple[float, float]:
    """(seconds, missing 0/1)."""
    return (min(float(value), cap), 0.0) if known and np.isfinite(value) else (cap, 1.0)


def inputs(s: Seen, move: str, server: str, signal_db: float, c: Context) -> np.ndarray:
    """The INPUTS of one choice. move: the area this decision is about; the response time counts from there, as in B6.
    For a missed move the ambulance is already there: 0 s, and the stay is the time left until the next area."""
    response = min(float(response_ms(c.ai_ms, s.load.get(server, 0.0), c.areas[server, move] * c.rtt_per_area_ms)),
                   c.response_cap_ms)
    if move == s.cur_edge:
        needed = (0.0, 0.0)
        stay = _time(s.next_in_s, s.next_edge is not None and s.prob >= MIN_PROB, c.time_cap_s)
    else:
        needed = _time(s.next_in_s, True, c.time_cap_s)
        stay = _time(s.stay_s, not s.stay_open, c.time_cap_s)
    return np.array([response, *needed, *stay, s.prob, signal_db], dtype=float)


# --- the models ------------------------------------------------------------------------------------------------
class Scaler(NamedTuple):
    mean: np.ndarray
    spread: np.ndarray                  # 0 = the input never changes: left out
    cost_mean: float
    cost_spread: float

    @classmethod
    def fit(cls, x: np.ndarray, cost: np.ndarray, leave_out=()) -> "Scaler":
        """x: one row per example. leave_out: names of inputs the models must not see."""
        x = np.asarray(x, dtype=float)
        spread = np.nanstd(x, axis=0)
        spread[[n in leave_out for n in INPUTS]] = 0.0
        return cls(np.nanmean(x, axis=0), np.where(spread > 1e-9, spread, 0.0), float(np.mean(cost)),
                   float(np.std(cost)) or 1.0)

    def x(self, raw: np.ndarray) -> np.ndarray:
        """Scaled inputs after a constant 1. A missing value counts as the average."""
        z = np.divide(raw - self.mean, self.spread, out=np.zeros(len(raw)), where=self.spread > 0)
        return np.concatenate([[1.0], np.nan_to_num(z)])

    def cost(self, cost: float) -> float:
        return (cost - self.cost_mean) / self.cost_spread


class Model:
    def __init__(self, scaler: Scaler, ridge: float):
        n = len(INPUTS) + 1
        self.scaler = scaler
        self.inv = {k: np.eye(n) / ridge for k in CHOICES}    # inverse of ridge + the sum of x x'
        self.sum = {k: np.zeros(n) for k in CHOICES}          # the sum of x x cost
        self.weights = {k: np.zeros(n) for k in CHOICES}
        self.seen = {k: 0 for k in CHOICES}

    def choose(self, offered: dict[str, np.ndarray], explore: float) -> str:
        """The choice with the lowest predicted cost minus explore x uncertainty. A tie: stay, then next."""
        def value(k):
            x = self.scaler.x(offered[k])
            return self.weights[k] @ x - explore * np.sqrt(x @ self.inv[k] @ x)
        return min((k for k in CHOICES if k in offered), key=value)

    def learn(self, choice: str, raw: np.ndarray, cost: float) -> None:
        x = self.scaler.x(raw)
        v = self.inv[choice] @ x
        self.inv[choice] -= np.outer(v, v) / (1.0 + x @ v)
        self.sum[choice] += self.scaler.cost(cost) * x
        self.weights[choice] = self.inv[choice] @ self.sum[choice]
        self.seen[choice] += 1


# --- the chooser -----------------------------------------------------------------------------------------------
class Decision(NamedTuple):
    t: int
    move: str                           # the area it is about
    choice: str
    x: np.ndarray


class LinUCB(DecideOnce):
    """pick(offered inputs) -> the name of the choice, e.g. lambda o: model.choose(o, 0) (frozen). signal: serving_signal."""

    def __init__(self, pick, context: Context, signal: pd.Series):
        super().__init__(self.best)
        self.pick, self.context, self.signal, self.decisions = pick, context, signal, []

    def best(self, s: Seen, move: str) -> str:
        servers = options(s, move, self.context.near)
        signal = float(self.signal.get(s.t, np.nan))
        offered = {k: inputs(s, move, e, signal, self.context) for k, e in servers.items()}
        choice = self.pick(offered)
        self.decisions.append(Decision(s.t, move, choice, offered[choice]))
        return servers[choice]


def decision_costs(log: pd.DataFrame, decisions: list[Decision], over_limit: np.ndarray, weights: dict) -> np.ndarray:
    """The real cost of the decisions of one run (0019). Counted are the seconds in which the ambulance is in the area the
    decision is about: from entering it, or from the decision if it is already there, until it enters the next area. So
    stay, next and neighbour are judged over the same seconds, in which the benefit of a move can be seen. If the
    ambulance goes to another area instead, no seconds count.
    A wasted preparation counts for the decision that started it. over_limit: per row of the log, the AI runs and answers
    too slowly."""
    out = np.zeros(len(decisions))
    if not len(out):
        return out
    t, cur = log.t_trip_s.to_numpy(), log.cur_edge.to_numpy()
    enters = np.flatnonzero(cur[1:] != cur[:-1]) + 1                  # rows in which a new area begins
    per_second = (weights["interruption_s"] * ~log.running.to_numpy(dtype=bool)
                  + weights["over_limit_s"] * np.asarray(over_limit, dtype=bool)
                  + weights["moves"] * (log.command.to_numpy() == "switch"))
    for k, d in enumerate(decisions):
        i = int(np.searchsorted(t, d.t))
        later = enters[enters > i]
        if cur[i] != d.move:                                          # a predicted move: starts when it happens
            if not len(later) or cur[later[0]] != d.move:
                continue
            i, later = later[0], later[1:]
        out[k] = per_second[i:later[0] if len(later) else len(t)].sum()
    seconds = [d.t for d in decisions]
    for p in ss.preparations(log).itertuples():
        k = np.searchsorted(seconds, p.start, side="right") - 1
        if not p.used and k >= 0:
            out[k] += weights["wasted"]
    return out
