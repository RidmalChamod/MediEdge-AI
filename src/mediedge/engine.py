"""Phase 5 engine: carries out the choice of Phase 4, one command per second (Phase 5 task 6, #115, decision 0020).

It replaces the simple preparation step of the test runner (runner.play(..., engine=Engine(...))) and joins:
trigger (when to start), preparation (its steps), patient_history (copy and check), safety (check, cancel, backup).

Every second, the first that fits:
1. A preparation is running. It is cancelled by the cancel rule or when it failed; or the AI switches, when the choice is
   ready, the ambulance has left its area (rules of the runner) and the patient history is the same on both servers.
2. The AI's own server is down (backup plan): wait for the server being prepared and switch as soon as it is ready. If
   nothing is being prepared, prepare the chosen server if it is safe, else the best free one (safety.backup_server).
3. A server is chosen: start when the trigger says so and the safety check allows it; else stay.

Failed preparation: started again once if there is still time before the move. If not, the AI stays, and that server is
not tried again before the ambulance enters another area.

Patient history when the AI's own server goes down: the copy on the prepared server is used if it is complete. If not, the
ambulance sends its own copy, which has every change (reason backup_own_copy; 0020, #121). The time to send it is not
measured yet and not counted.

fallback in the log: "" = the choice of Phase 4; stay = the plan was rejected; prepared / plan / neighbour = the AI's server
is down and the backup is the server already being prepared / the chosen server / the best free one.
"""
from __future__ import annotations

from typing import NamedTuple

import numpy as np
import pandas as pd

from mediedge import patient_history as ph
from mediedge import preparation as pr
from mediedge import safety, trigger

REJECTED = ("unknown_server", "target_down", "target_full", "no_gpu_memory", "over_limit", "prep_failed")


class Setup(NamedTuple):
    """What stays the same for all trips."""
    near: dict                          # edge_servers.neighbours
    areas: dict                         # (from, to) -> server areas between them
    limit_ms: float
    trigger: dict                       # trigger.load_config()
    preparation: dict                   # preparation.load_config()
    safety: dict                        # safety.load_config()
    at_once: bool = False               # start as soon as a server is chosen: for the comparison, and for a method
    #                                     that knows no route and so has no time (B5)


class Action(NamedTuple):
    command: str                        # wait / start / cancel / switch
    reason: str
    prep_edge: str | None               # also on the second in which the preparation ends
    prep_state: str                     # none / preparing / ready / failed
    fallback: str
    running: bool


class Engine:
    """One trip in one repeat: make a new one for every trip. rules: runner.Rules."""

    def __init__(self, trip_id: str, repeat: int, first_edge: str, rules, setup: Setup, damage=()):
        """damage: seconds in which the change sent to the new server arrives damaged (test cases)."""
        self.trip_id, self.repeat, self.rules, self.setup, self.damage = trip_id, repeat, rules, setup, set(damage)
        self.ai, self.home, self.cur = first_edge, None, first_edge
        self.p: pr.Preparation | None = None
        self.cancel: safety.CancelRule | None = None
        self.switching = 0                                    # seconds left in which a switch keeps the AI off
        self.tries: dict[str, int] = {}                       # server -> preparations in a row that failed by themselves
        self.blocked: set[str] = set()                        # not tried again in this area
        self.backup = ""                                      # what kind of backup is being prepared
        self.old, self.new = ph.History(), None               # patient history on the AI's server / on the new one

    @property
    def prep_edge(self) -> str | None:
        return self.p.edge if self.p else None

    # --- the steps ---------------------------------------------------------------------------------------------
    def _start(self, edge: str, t: int, cur: str) -> None:
        cfg = self.setup.preparation
        work_s, fail_after = pr.draw(self.trip_id, self.repeat, edge, self.tries.get(edge, 0) + 1, self.rules.prep_s,
                                     self.setup.trigger["prep_spread"], cfg)
        self.p, self.home, self.new = pr.Preparation(edge, t, work_s, fail_after), cur, None
        self.cancel = safety.CancelRule(self.rules.cancel_after_s, self.rules.full_after_s)

    def _history(self, t: int, runs: bool, ai_up: bool) -> None:
        """Copy when the new AI is warm, then send every change. One change per second in which the AI runs."""
        if self.p and self.p.state == "ready" and self.new is None and ai_up:
            self.new = ph.copy_of(self.old)
        if runs:
            change = self.old.add(f"second {t}")
            if self.new is not None:
                self.new.apply(change._replace(data="damaged") if t in self.damage else change)

    def _switch(self) -> None:
        self.p.end("used")
        self.old = self.new
        self.ai, self.switching = self.p.edge, self.rules.switch_s
        self.p, self.new, self.backup = None, None, ""
        self.tries, self.blocked = {}, set()

    def _stop(self, how: str) -> None:
        self.p.end(how)
        self.p, self.new = None, None

    # --- one second --------------------------------------------------------------------------------------------
    def step(self, seen, choice: str | None, no_view: bool, late: bool, needed_in_s: float, up: dict) -> Action:
        """seen: runner.Seen. choice: the chosen server, None = stay. no_view: nothing chosen and nothing predicted.
        late: the choice is for a move that has already happened. up: server -> is it on."""
        t, cur, free = seen.t, seen.cur_edge, seen.free
        if cur != self.cur:
            self.cur, self.blocked, self.tries = cur, set(), {}
        ai_up = up.get(self.ai, True)
        if self.p:
            self.p.update(t)
        self._history(t, ai_up and not self.switching, ai_up)

        shown = self.prep_edge
        state = "none" if not self.p else self.p.state
        command, reason, fallback = "wait", "", ""
        if self.p:
            command, reason, fallback = self._running_preparation(t, seen, choice, no_view, late, needed_in_s, up, ai_up)
            if command == "cancel" and reason == "target_down":
                state = "failed"
        elif not ai_up:
            reason = "current_down"
            target, fallback = self._backup(seen, choice, up)
            if target:
                self.backup, command = fallback, "start"
        elif choice is not None:
            target = choice
            go, reason = (True, "at_once") if self.setup.at_once else trigger.decide(
                needed_in_s, self.rules.prep_s, self.setup.trigger, seen.prob)
            if go:
                bad = "prep_failed" if choice in self.blocked else self._check(seen, choice, up, late)
                command, reason, fallback = ("wait", bad, "stay") if bad else ("start", reason, "")
        if command == "start":
            self._start(target, t, cur)
            shown, state = target, "preparing"
        running = up.get(self.ai, True) and self.switching == 0
        self.switching = max(0, self.switching - 1)
        return Action(command, reason, shown, state, fallback, running)

    def _check(self, seen, target: str, up: dict, late: bool) -> str:
        arrived = late or target == seen.cur_edge or seen.next_edge is None
        s = self.setup
        area = seen.cur_edge if arrived or (seen.next_edge, seen.next_edge) not in s.areas else seen.next_edge
        return safety.check_plan(target, self.ai, area, seen.load, up, seen.free, s.areas, s.limit_ms, s.safety)

    def _backup(self, seen, choice: str | None, up: dict) -> tuple[str | None, str]:
        if choice is not None and not self._check(seen, choice, up, True):
            return choice, "plan"
        target = safety.backup_server(self.ai, seen.cur_edge, self.setup.near, seen.load, seen.free)
        return target, "neighbour" if target else ""

    def _running_preparation(self, t, seen, choice, no_view, late, needed_in_s, up, ai_up) -> tuple[str, str, str]:
        p, cur = self.p, seen.cur_edge
        stop = self.cancel.step(p.edge, choice, no_view, cur, up, seen.free, needed=not ai_up, late=late)
        if stop:
            self._stop("failed" if stop == "target_down" else "cancelled")
            self.backup = ""
            return "cancel", stop, "" if ai_up else "prepared"
        if p.state == "failed":
            self.tries[p.edge] = self.tries.get(p.edge, 0) + 1
            in_time = choice == p.edge and needed_in_s >= trigger.planned_prep_s(self.rules.prep_s, self.setup.trigger)
            if ai_up and not (in_time and self.tries[p.edge] < self.setup.preparation["max_tries"]):
                self.blocked.add(p.edge)
            self.p, self.new, self.backup = None, None, ""
            return "cancel", "prep_failed", ""
        usable = p.state == "ready" and seen.free.get(p.edge, True) and not self.switching
        if not ai_up:
            kind = self.backup or "prepared"
            if not usable:
                return "wait", "current_down", kind
            reason = "backup"
            if self.new is None or not ph.same(self.old, self.new):
                # the AI's server is gone; self.old stands for the ambulance's own copy, which has the same changes
                self.new, reason = ph.copy_of(self.old), "backup_own_copy"
            self._switch()
            return "switch", reason, kind
        if usable and choice == p.edge and (self.rules.early_switch or late or cur != self.home or p.edge == cur):
            if not ph.same(self.old, self.new):
                p.copy_again(t, self.setup.preparation["copy_again_s"])
                self.new = None
                return "wait", "history_differs", ""
            self._switch()
            return "switch", "", ""
        return "wait", "", ""


def totals(log: pd.DataFrame) -> dict:
    """Extra counts of played trips, next to runner.totals: seconds in which a new server was ready but not used yet,
    plans rejected by the safety check (a plan rejected for several seconds in a row counts once per reason), and
    switches for which the ambulance has to send its own copy of the patient history."""
    keys = ["trip_id", "repeat"] if "repeat" in log.columns else ["trip_id"]
    no = log.fallback.eq("stay") & log.reason.isin(REJECTED)
    d = log[no]
    before = d.groupby(keys)[["t_trip_s", "target_edge", "reason"]].shift()
    first = ~((d.t_trip_s - before.t_trip_s == 1) & (d.target_edge == before.target_edge) & (d.reason == before.reason))
    return {"idle_ready_s": int(((log.prep_state == "ready") & log.command.ne("switch")).sum()),
            "rejected": int(np.sum(first)), "rejected_over_limit": int((first & d.reason.eq("over_limit")).sum()),
            "own_copy": int(log.reason.eq("backup_own_copy").sum())}
