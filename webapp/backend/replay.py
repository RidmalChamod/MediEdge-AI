"""Recorded simulation trips (data/*.json, made by scripts/sim/export_webapp_data.py)."""
from __future__ import annotations

import json
from pathlib import Path

DATA = Path(__file__).with_name("data")
CANCELLED = {"target_down": "it went down", "target_full": "it is full", "already_elsewhere": "the ambulance is already in another area",
             "choice_changed": "another computer is better now", "not_predicted": "the ambulance is not going there",
             "prep_failed": "the preparation failed"}
NOT_USED = {"target_down": "is down", "target_full": "is full", "no_gpu_memory": "has no free memory",
            "over_limit": "would be too slow", "prep_failed": "failed before"}


def events(r: dict, prep_s: int) -> list[dict]:
    """What happened on a trip, in plain words: t, who (signal / computer / planner / system), kind (info / ok / warn), text."""
    out: list[dict] = []
    add = lambda t, who, kind, text: out.append({"t": t, "who": who, "kind": kind, "text": text})     # noqa: E731
    add(0, "system", "info", f"Trip started in area {r['area'][0]}. The AI runs there.")
    told = None                                                      # the last next area that was announced
    for t in range(r["seconds"]):
        was = max(0, t - 1)
        nxt, cmd, why, prep = r["next"][t], r["command"][t], r["reason"][t], r["prep"][t]
        if nxt and nxt != told and nxt != r["area"][t] and r["next_in"][t] >= 3:
            told = nxt
            add(t, "signal", "info", f"Next area: {nxt}, in about {r['next_in'][t]} s.")
        if cmd == "start":
            add(t, "planner", "info", f"Getting the AI ready at {prep} (takes {prep_s} s).")
        if r["prep_state"][t] == "ready" and r["prep_state"][was] != "ready":
            add(t, "computer", "ok", f"The AI is ready at {prep}.")
        if cmd == "cancel":
            add(t, "planner", "warn", f"Stopped preparing {prep}: {CANCELLED.get(why, why)}.")
        if cmd == "wait" and why in NOT_USED and why != r["reason"][was]:
            add(t, "computer", "warn", f"The chosen computer {NOT_USED[why]}. Not used.")
        if r["area"][t] != r["area"][was]:
            near = "" if r["ai"][t] == r["area"][t] else f" The AI stays at {r['ai'][t]} for now."
            add(t, "signal", "info", f"The ambulance entered area {r['area'][t]}.{near}")
        if cmd == "switch":
            add(t, "planner", "ok", f"The AI moved to {r['ai'][t]}.")
        if not r["on"][t] and (t == 0 or r["on"][was]):
            n = next((i for i, x in enumerate(r["on"][t:]) if x), len(r["on"]) - t)
            add(t, "system", "warn", f"No AI on a computer for {n} s. The backup AI in the ambulance has to help.")
    last = r["seconds"] - 1
    add(last, "system", "ok", f"Arrived. The AI on the computers stopped for {r['on'].count(0)} s, today {r['others']['today'].count(0)} s.")
    return out


class Replays:
    def __init__(self, folder: Path = DATA):
        load = lambda name: json.loads((folder / name).read_text(encoding="utf-8"))                   # noqa: E731
        self.map, self.results, raw = load("map.json"), load("results.json"), load("replays.json")
        self.agent = load("agent_demo.json")
        self.by_id = {r["id"]: {**r, "prep_s": raw["prep_s"], "switch_s": raw["switch_s"], "events": events(r, raw["prep_s"])}
                      for r in raw["replays"]}

    def short(self) -> list[dict]:
        return [{k: r[k] for k in ("id", "traffic", "km", "seconds", "from", "areas")} for r in self.by_id.values()]

    def ai(self, replay_id: str, t: int) -> dict:
        """The connection and the AI at second t, for the crew."""
        r = self.by_id[replay_id]
        t = min(max(t, 0), r["seconds"] - 1)
        return {"on": bool(r["on"][t]), "server": r["ai"][t], "area": r["area"][t], "tower": r["tower"][t]}

    def stopped(self, replay_id: str, t: int) -> int:
        """Seconds without the AI on a server up to second t."""
        return self.by_id[replay_id]["on"][:t + 1].count(0)

    def stopped_today(self, replay_id: str, t: int) -> int:
        """The same for today's method on the same trip."""
        return self.by_id[replay_id]["others"]["today"][:t + 1].count(0)
