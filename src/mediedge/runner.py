"""Test runner: plays a trip second by second and records where the AI runs (Phase 4 task 3, #95).

Every second:
1. the chooser sees what is known at that second (Seen) and names the server the AI should run on. The AI's own
   server = a decision to stay; None = no choice (the AI stays);
2. the runner starts, continues or cancels one preparation, or switches the AI (one command per second, 0020);
3. it records where the AI runs and whether it runs.

Rules:
- One preparation at a time. It is ready prep_s seconds after its start.
- It is cancelled when its server goes down, after full_after_s seconds in a row in which the server is full, or after
  cancel_after_s seconds in a row in which the choice is another one (another server, or stay). No prediction is not
  another choice: the preparation is kept, and cancelled after HORIZON_S (60 s, as 0017). This matters: the road graph
  often stops predicting a few seconds before the ambulance arrives.
- It is cancelled at once when the choice is another server and the move has already happened: the ambulance is in that
  server's area, or the move is late (below).
- The AI switches when the chosen server is ready and the ambulance has left the area it was in when the preparation
  started (early_switch: as soon as it is ready). It never switches to a server that is not the choice of that second.
- Late move: when the chooser says that its choice is for a move that has already happened (its attribute `late`), the AI
  switches as soon as the server is ready, also to a free neighbour.
- A move costs switch_s seconds in which the AI does not run.
- New server not ready in time: "runs" = the AI keeps running on the old server (main case of 0019); "stops" = the AI
  does not run until the new server is ready (as 0017).
- A server that is down or full is not started and not switched to.
- With an engine (engine.Engine, Phase 5, #115) all of this is replaced by the rules of 0020, which add waiting before a
  preparation starts, the safety check, the patient history and failures of the server the AI runs on.

needed_in_s (for the timing trigger, 0020): the predicted time to the next server, also when a free neighbour is chosen;
0 when the ambulance is already in the area of the chosen server, and for a late move; empty without a predicted time.

Limit: the ambulance's server area is that of the answer key, where site visits under 10 s are ignored (data.md section
9). A live system cannot know yet that a visit will be short, so the results are slightly optimistic.

    from mediedge import runner
    log = runner.play(trip, runner.always_move, runner.Rules(prep_s=20, case="runs"), state)
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, NamedTuple

import numpy as np
import pandas as pd

from mediedge.config import REPO_ROOT
from mediedge.preparations import HORIZON_S, MIN_PROB
from mediedge.scoring import prepare

CONFIG_FILE = REPO_ROOT / "configs" / "runner.json"
CASES = ("runs", "stops")


def load_config(path: Path | str = CONFIG_FILE) -> dict:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    cfg = {k: v for k, v in raw.items() if not k.startswith("_")}
    missing = {"prep_time_s", "switch_s", "cancel_after_s", "full_after_s", "early_switch"} - set(cfg)
    if missing:
        raise ValueError(f"{path}: missing {sorted(missing)}")
    return cfg


@dataclass(frozen=True)
class Rules:
    """The rules of one run."""
    prep_s: int
    switch_s: int = 0
    case: str = "runs"
    cancel_after_s: int = 5
    full_after_s: int = 5
    early_switch: bool = False

    def __post_init__(self):
        if self.case not in CASES:
            raise ValueError(f"case must be one of {CASES}")
        if self.prep_s < 1 or self.switch_s < 0 or self.cancel_after_s < 1 or self.full_after_s < 1:
            raise ValueError("prep_s, cancel_after_s and full_after_s must be 1 or more, switch_s 0 or more")


class Seen(NamedTuple):
    """What a chooser may know at one second. No real future and no real average load in here."""
    t: int
    cur_edge: str                       # the ambulance's server area
    ai_edge: str                        # where the AI runs
    prep_edge: str | None               # the server being prepared
    next_edge: str | None               # predicted next server
    next_in_s: float                    # predicted seconds until there
    prob: float                         # its probability (1 if the predictor gives none)
    stay_s: float                       # expected stay there (NaN if the predictor gives none)
    stay_open: bool                     # the stay goes on past what the route shows: stay_s is a minimum
    after_edge: str | None              # the server after it
    load: dict                          # server -> load now
    free: dict                          # server -> up and not full
    signal: dict                        # server -> SINR of its strongest tower now, dB (empty if not given)


Chooser = Callable[[Seen], "str | None"]


def predicted(s: Seen) -> bool:
    """A next server is predicted within the horizon with enough probability (rule of 0017)."""
    return s.next_edge is not None and s.next_in_s <= HORIZON_S and s.prob >= MIN_PROB


def always_move(s: Seen) -> str | None:
    """The AI follows the ambulance: to its area if the AI is somewhere else, otherwise to the next server predicted
    (see predicted)."""
    if s.ai_edge != s.cur_edge:
        return s.cur_edge
    return s.next_edge if predicted(s) else None


# --- input -----------------------------------------------------------------------------------------------------
def trip_rows(pred: pd.DataFrame, truth: pd.DataFrame, edge_map: dict) -> pd.DataFrame:
    """Per trip and second: trip_id, traffic, seed, t_trip_s, cur_edge and the prediction (next_edge, next_in_s, prob,
    stay_s, stay_open, after_edge). Uses pred_next_edge and pred_edge_prob if the file has them (data.md section 11), otherwise
    the edge server of pred_site."""
    df = prepare(pred, truth, edge_map)
    out = df[["trip_id", "traffic", "seed", "t_trip_s", "cur_edge"]].copy()
    if "pred_next_edge" in pred.columns:
        cols = [c for c in ("pred_next_edge", "pred_next_edge_in_s", "pred_edge_prob", "stay_s", "stay_open",
                          "after_edge")
                if c in pred.columns]
        p = pred[["trip_id", "t_trip_s", *cols]].copy()
        p["t_trip_s"] = p.t_trip_s.round().astype(int)
        out = out.merge(p, on=["trip_id", "t_trip_s"], how="left", validate="one_to_one").rename(
            columns={"pred_next_edge": "next_edge", "pred_next_edge_in_s": "next_in_s", "pred_edge_prob": "prob"})
    else:
        out["next_edge"], out["next_in_s"] = df.pred_edge, df.pred_edge_in_s
        if "prob" in df.columns:
            out["prob"] = df.prob
    out["prob"] = out.prob.fillna(0.0) if "prob" in out.columns else 1.0
    if "stay_s" not in out.columns:
        out["stay_s"] = np.nan
    out["stay_open"] = out.stay_open.eq(True) if "stay_open" in out.columns else False
    if "after_edge" not in out.columns:
        out["after_edge"] = None
    for c in ("next_edge", "after_edge"):
        out[c] = out[c].astype(object).where(out[c].notna(), None)
    out["next_in_s"] = out.next_in_s.astype(float).fillna(np.inf)       # no time: not within any horizon
    return out.sort_values(["trip_id", "t_trip_s"], ignore_index=True)


# --- one trip --------------------------------------------------------------------------------------------------
def play(trip: pd.DataFrame, choose: Chooser, rules: Rules, state: pd.DataFrame | None = None,
         load_max: float = 0.99, signal: pd.DataFrame | None = None, engine=None) -> pd.DataFrame:
    """Play one trip (rows of trip_rows). state: edge_servers.server_state of the trip, or None = every server is free
    (load 0). signal: seconds x servers, SINR of the strongest tower (choosers.server_signals). engine: engine.Engine of
    this trip, instead of the simple preparation step. Returns one row per second: the choice and the action of the shared
    data format, plus cur_edge, running and load (of the server the AI runs on)."""
    if state is not None:
        load_t = state.pivot(index="t_trip_s", columns="edge_id", values="load")
        up_t = state.pivot(index="t_trip_s", columns="edge_id", values="up").astype(bool)
        names = list(load_t.columns)
        loads = dict(zip(load_t.index, load_t.to_numpy()))
        frees = dict(zip(load_t.index, (up_t & (load_t < load_max)).to_numpy()))
        ups = dict(zip(up_t.index, up_t.to_numpy()))
    if signal is not None:
        heard = {t: {e: x for e, x in zip(signal.columns, v) if x == x} for t, v in zip(signal.index, signal.to_numpy())}
    ai = trip.cur_edge.iat[0]                             # the AI starts where the ambulance starts
    prep = home = None                                    # server being prepared; ambulance area at its start
    ready_at = 0
    other = silent = full = 0                             # seconds in a row: another choice / no prediction / full
    switching = 0                                         # seconds left in which a switch keeps the AI off
    log = []
    cols = ("t_trip_s", "cur_edge", "next_edge", "next_in_s", "prob", "stay_s", "stay_open", "after_edge")
    for t, cur, nxt, nxt_in, prob, stay, is_open, after in zip(*(trip[c].to_numpy() for c in cols)):
        t = int(t)
        if state is None:
            load = free = up = {}
        else:
            load, free, up = (dict(zip(names, x[t])) for x in (loads, frees, ups))
        seen = Seen(t, cur, ai, prep, nxt, float(nxt_in), float(prob), float(stay), bool(is_open), after, load, free,
                    heard.get(t, {}) if signal is not None else {})
        choice = choose(seen)
        decided = choice is not None                      # also a decision to stay
        late = getattr(choose, "late", False)             # the choice is for a move that has already happened
        if choice == ai:
            choice = None
        command, reason, target, fallback = "wait", "", choice, ""
        no_view = not decided and not predicted(seen)
        needed = np.nan
        if target is not None:
            needed = 0.0 if target == cur or late else nxt_in if np.isfinite(nxt_in) else np.nan

        if engine is not None:
            command, reason, shown, prep_state, fallback, running = engine.step(seen, choice, no_view, late, needed, up)
            ai, prep, home = engine.ai, engine.prep_edge, engine.home
        elif prep is not None:
            other = other + 1 if choice != prep and not no_view else 0
            silent = silent + 1 if no_view else 0
            full = full + 1 if up.get(prep, True) and not free.get(prep, True) else 0
            if not up.get(prep, True):
                command, reason = "cancel", "target_down"
            elif full >= rules.full_after_s:
                command, reason = "cancel", "target_full"
            elif choice is not None and choice != prep and (choice == cur or late):
                command, reason = "cancel", "already_elsewhere"
            elif other >= rules.cancel_after_s:
                command, reason = "cancel", "choice_changed"
            elif silent > HORIZON_S:
                command, reason = "cancel", "not_predicted"
            elif (choice == prep and t >= ready_at and free.get(prep, True) and not switching
                  and (rules.early_switch or late or cur != home or prep == cur)):
                command = "switch"
        elif choice is not None:
            if free.get(choice, True):
                command = "start"
            else:                                         # a server that is down or full cannot be chosen
                reason = "target_full" if up.get(choice, True) else "target_down"
                choice = None

        if engine is None:
            shown = prep                                  # what the row shows: also a preparation that ends now
            if command == "start":
                prep = shown = choice
                home, ready_at, other, silent, full = cur, t + rules.prep_s, 0, 0, 0
            elif command == "cancel":
                prep = None
            elif command == "switch":
                ai, prep, switching = prep, None, rules.switch_s
            running = switching == 0
            if switching:
                switching -= 1
            prep_state = "none" if shown is None else "ready" if t >= ready_at else "preparing"
        if rules.case == "stops" and target is not None and target != ai and reason != "over_limit":    # = stay
            if target == cur or late or (prep == target and cur != home):
                running = False                           # the ambulance has moved on, the new server is not ready
        log.append((t, cur, "stay" if target is None else "move", target, needed, command, reason, shown,
                    prep_state, ai, fallback, running, load.get(ai, 0.0)))
    out = pd.DataFrame(log, columns=["t_trip_s", "cur_edge", "action", "target_edge", "needed_in_s", "command", "reason",
                                     "prep_edge", "prep_state", "ai_edge", "fallback", "running", "load"])
    out.insert(0, "trip_id", trip.trip_id.iat[0])
    return out


def totals(log: pd.DataFrame) -> dict:
    """Counts of one or more played trips. wasted: preparations the AI did not switch to (cancelled, or not used
    when the trip ended). The full scoring of 0019 is Phase 4 task 4."""
    n = log.command.value_counts()
    starts, moves = int(n.get("start", 0)), int(n.get("switch", 0))
    return {"interruption_s": int((~log.running).sum()), "preparations": starts, "wasted": starts - moves,
            "moves": moves, "ai_elsewhere_s": int((log.ai_edge != log.cur_edge).sum())}
