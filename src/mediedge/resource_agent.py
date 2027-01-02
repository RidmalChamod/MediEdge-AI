"""Resource Agent: messages, instructions and the check of its answers (Phase 6 task 3, #138; format proposed in #126).

The Resource Agent answers one question for the Coordinator: which of the possible servers can take the AI, and how fast
would each one answer? It does not choose a server. Code fills in all numbers, the status and the alert. The model does
only what code cannot do: it reads the notices of the server operators and says which server will stop, and when.
(In the first try the model also had to copy the server list: 14 of 32 answers were right.)

    message(...)          the input of one decision, from what a chooser may know (runner.Seen)
    with_notices(...)     the same message with notices; the model sees only their text
    reference(message)    the answer without the model: everything from code, the notices not read
    right_answer(...)     the answer a perfect agent gives, from the stored meaning of the notices
    check(text, message)  the safety check of the model's answer: (whole answer for the Coordinator or None, problems)
    SYSTEM_PROMPT         the instructions for the model
    ANSWER_SCHEMA         the JSON format, for models that can be held to a schema (Ollama `format`)

Without a notice the model is not needed: use reference().
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import NamedTuple

from mediedge.choosers import options
from mediedge.config import REPO_ROOT
from mediedge.edge_servers import response_ms
from mediedge.network_agent import MAX_REASON_WORDS, parse

NOTICES_FILE = REPO_ROOT / "configs" / "notices.json"
STATUS = ("ok", "slow", "full", "down", "going_down")
ALERTS = ("none", "maintenance", "server_down", "no_good_server")      # from harmless to serious
ENTRY_FIELDS = ("edge", "what", "stops", "when")           # the model's answer, one entry per notice

ANSWER_SCHEMA = {
    "type": "object",
    "properties": {"notices": {"type": "array", "items": {
        "type": "object",
        "properties": {"edge": {"type": "string"}, "what": {"type": "string"}, "stops": {"type": "boolean"},
                       "when": {"type": ["string", "null"]}},
        "required": list(ENTRY_FIELDS)}}},
    "required": ["notices"],
}

SYSTEM_PROMPT = """You are the Resource Agent of an ambulance edge-AI system. An AI service for the patient runs on an edge server. You read the notices of the server operators and say which servers will stop. Code does everything else.

You get one JSON message with "notices". Answer with one entry for every notice, in the same order:
- "edge": the server the notice is about, copied from the text.
- "what": in at most 8 words, what happens to that server.
- "stops": true if the server will stop, restart, reboot, go offline or be switched off. false if it keeps running, works again, or if the work is finished or cancelled.
- "when": the words of the notice that say when, copied exactly, for example "in 90 seconds" or "soon". null if it says nothing about the time.

Example: {"notices": ["E-90 is switched off in 15 seconds.", "E-91 is repaired and runs again."]}
Answer: {"notices": [{"edge": "E-90", "what": "it is switched off", "stops": true, "when": "in 15 seconds"}, {"edge": "E-91", "what": "it runs again", "stops": false, "when": null}]}"""


# --- notices ---------------------------------------------------------------------------------------------------
class Notice(NamedTuple):
    """One notice with its meaning. The model only gets the text; the meaning is the right answer of the test."""
    text: str
    edge: str
    stops: bool                                            # the server will stop
    down_in_s: float | None                                # seconds until then, None if it does not stop or gives no time


def load_notices(edge: str, group: str = "examples", path: Path | str = NOTICES_FILE) -> list[Notice]:
    """The texts of one group of configs/notices.json, written for one server."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))[group]
    return [Notice(n["text"].replace("{edge}", edge), edge, n["stops"], n["down_in_s"]) for n in raw]


def names(text: str, edge: str) -> bool:
    """The text names this server (E-1 is not found in E-10)."""
    return re.search(rf"(?<![\w-]){re.escape(edge)}(?![\w-])", text) is not None


def numbers(text: str) -> set[float]:
    """The numbers of a text, without those in server names."""
    return {float(x) for x in re.findall(r"(?<![\w.-])\d+(?:\.\d+)?(?![\w-])", text)}


# --- messages --------------------------------------------------------------------------------------------------
def status_of(load: float, free: bool, ms: float, load_max: float, limit_ms: float, up: bool | None = None) -> str:
    """down, full, slow or ok. up None = not given: a server that cannot be chosen and is not full is down."""
    if up is False or (up is None and not free and load < load_max):
        return "down"
    if not free or load >= load_max:
        return "full"
    return "slow" if ms > limit_ms else "ok"


def message(trip_id: str, seen, move: str, near: dict, areas: dict, ai_ms: float, rtt_per_area_ms: float, load_max: float,
            limit_ms: float, up: dict | None = None) -> dict:
    """The input of one decision. seen: runner.Seen; move: the area the decision is for (the predicted one, or the one the
    ambulance is in). The same servers as B6: where the AI runs, the area's own server and its free neighbour with the lowest
    load. Different from B6, the first two are also shown when they are full or down, so that the Coordinator knows why they
    cannot be used. response_ms: expected average for the area `move`, null if the server is down."""
    edges = {"stay": seen.ai_edge}
    if move != seen.ai_edge:
        edges["next"] = move
    other = options(seen, move, near).get("neighbour")
    if other:
        edges["neighbour"] = other
    servers = []
    for role, e in edges.items():
        load = float(seen.load.get(e, 0.0))
        ms = round(float(response_ms(ai_ms, load, areas[e, move] * rtt_per_area_ms)), 1)
        status = status_of(load, seen.free.get(e, True), ms, load_max, limit_ms, None if up is None else up.get(e, True))
        down = status == "down"
        servers.append({"edge": e, "role": role, "load": None if down else round(load, 2),
                        "response_ms": None if down else ms, "status": status})
    return {"trip_id": trip_id, "t_trip_s": int(seen.t), "for_area": move, "servers": servers, "notices": []}


def with_notices(msg: dict, notices: list[Notice]) -> dict:
    return {**msg, "notices": [n.text for n in notices]}


def model_view(msg: dict) -> dict:
    """What the model sees: only the notices. With the server list it mixed up the servers."""
    return {"notices": msg["notices"]}


# --- the rules as code -----------------------------------------------------------------------------------------
def alert_of(servers: list[dict]) -> str:
    """The most serious alert of these servers."""
    have = {s["status"] for s in servers}
    if "ok" not in have:
        return "no_good_server"
    return "server_down" if "down" in have else "maintenance" if "going_down" in have else "none"


def _answer(msg: dict, stops: list[tuple[str, float | None]], reason: str = "") -> dict:
    """The whole answer for the Coordinator: the values of the message, and the servers that will stop (server, seconds or
    None). Two notices for the same server: the earlier one counts. A server that is down stays down."""
    servers = []
    for s in msg["servers"]:
        out = {"edge": s["edge"], "status": s["status"], "response_ms": s["response_ms"], "down_in_s": None}
        times = [t for e, t in stops if e == s["edge"]]
        if times and s["status"] != "down":
            out.update(status="going_down", down_in_s=min((t for t in times if t is not None), default=None))
        servers.append(out)
    return {"servers": servers, "alert": alert_of(servers), "reason": reason}


def reference(msg: dict) -> dict:
    """The answer without the model: used when there is no notice, and when the model's answer is rejected or late. The
    notices are not read."""
    return _answer(msg, [])


def right_answer(msg: dict, notices: list[Notice]) -> dict:
    """The answer a perfect agent gives, from the stored meaning of the notices."""
    return _answer(msg, [(n.edge, n.down_in_s) for n in notices if n.stops])


def perfect_model(notices: list[Notice]) -> str:
    """What a perfect model writes for these notices (for tests without a model)."""
    return json.dumps({"notices": [{"edge": n.edge, "what": "it stops" if n.stops else "it keeps running", "stops": n.stops,
                                    "when": f"in {n.down_in_s} seconds" if n.down_in_s is not None else None} for n in notices]})


# --- the safety check ------------------------------------------------------------------------------------------
def seconds_in(text: str) -> float | None:
    """The time of a text in seconds ("in 45 seconds", "45 s"), or None. Other units are not read (#126: seconds only)."""
    m = re.search(r"(?<![\w.-])(\d+(?:\.\d+)?)\s*(?:s|secs?|seconds?)\b", text, re.IGNORECASE)
    return float(m.group(1)) if m else None


def check(text: str, msg: dict) -> tuple[dict | None, list[str]]:
    """The safety check of the model's answer. Returns the whole answer for the Coordinator if it passes, else None, and the
    list of problems:
      not_json, missing:<field>, bad:<field>   the format and the type of each field
      wrong_notices                            not one entry for every notice
      unknown_edge                             the notice does not name that server
      bad:when                                 for a server that stops: a time that is not in the notice, a number without
                                               seconds, or no time although the notice gives one in seconds
    It cannot see that a notice was not understood: "stops": false for a server that will stop passes, and so does the
    opposite. The tests count that with right_answer()."""
    ans = parse(text)
    if ans is None:
        return None, ["not_json"]
    if "notices" not in ans:
        return None, ["missing:notices"]
    entries = ans["notices"]
    if not isinstance(entries, list) or not all(isinstance(e, dict) for e in entries):
        return None, ["bad:notices"]
    problems = []
    for e in entries:
        problems += [f"missing:{k}" for k in ENTRY_FIELDS if k not in e]
        problems += [f"bad:{k}" for k, ok in (("edge", str), ("what", str), ("stops", bool), ("when", (str, type(None))))
                     if k in e and not isinstance(e[k], ok)]
    if problems:
        return None, list(dict.fromkeys(problems))
    if len(entries) != len(msg["notices"]):
        return None, ["wrong_notices"]

    stops = []
    for e, notice in zip(entries, msg["notices"]):
        if not e["edge"] or not names(notice, e["edge"]):
            problems.append("unknown_edge")
        if not e["stops"]:
            continue
        when = e["when"] or ""
        time = seconds_in(when)
        if time is None:                                   # "soon" for "shortly" is fine: these words are not used
            wrong = bool(numbers(when)) or seconds_in(notice) is not None
        else:
            wrong = when.lower() not in notice.lower()
        if wrong:
            problems.append("bad:when")
        stops.append((e["edge"], time))
    if problems:
        return None, list(dict.fromkeys(problems))
    reason = "; ".join(f"{e['edge']}: {e['what']}" for e in entries)
    return _answer(msg, stops, " ".join(reason.split()[:MAX_REASON_WORDS])), []
