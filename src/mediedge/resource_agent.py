"""Resource Agent: messages, instructions and the check of its answers (Phase 6 task 3, #138; format proposed in #126).

The Resource Agent answers one question for the Coordinator: which of the possible servers can take the AI, and how fast
would each one answer? It does not choose a server. Every number is copied from the message, so code can check it. Its own
work is to read the notices of the server operators, short texts that our other methods cannot use.

    message(...)          the input of one decision, from what a chooser may know (runner.Seen)
    with_notices(...)     the same message with notices; the model sees only their text
    reference(message)    the answer of the rules as code. They ignore the notices: reading is the agent's work
    right_answer(...)     the answer a perfect agent gives, from the stored meaning of the notices
    check(text, message)  the safety check of the answer: (answer or None, list of problems)
    SYSTEM_PROMPT         the instructions for the model
    ANSWER_SCHEMA         the JSON format, for models that can be held to a schema (Ollama `format`)
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import NamedTuple

from mediedge.choosers import options
from mediedge.config import REPO_ROOT
from mediedge.edge_servers import response_ms
from mediedge.network_agent import MAX_REASON_WORDS, _is_num, parse

NOTICES_FILE = REPO_ROOT / "configs" / "notices.json"
STATUS = ("ok", "slow", "full", "down", "going_down")
ALERTS = ("none", "maintenance", "server_down", "no_good_server")      # from harmless to serious
FIELDS = ("servers", "alert", "reason")
SERVER_FIELDS = ("edge", "status", "response_ms", "down_in_s")
TOLERANCE_MS = 0.051                                       # response times are sent rounded to 0.1 ms

ANSWER_SCHEMA = {
    "type": "object",
    "properties": {
        "servers": {"type": "array", "items": {
            "type": "object",
            "properties": {
                "edge": {"type": "string"},
                "status": {"type": "string", "enum": list(STATUS)},
                "response_ms": {"type": ["number", "null"]},
                "down_in_s": {"type": ["number", "null"]},
            },
            "required": list(SERVER_FIELDS)}},
        "alert": {"type": "string", "enum": list(ALERTS)},
        "reason": {"type": "string"},
    },
    "required": list(FIELDS),
}

SYSTEM_PROMPT = """You are the Resource Agent of an ambulance edge-AI system. An AI service for the patient runs on an edge \
server near the ambulance and may move to another one. You tell the Coordinator which of the listed servers can take the \
AI and how fast each one would answer. You do not choose a server.

You get one JSON message:
- "servers": at most three. "role": "stay" = the AI runs there now, "next" = the area the ambulance enters, "neighbour" = a \
free server next to it. "load" is from 0 to 1. "response_ms" is the expected answer time. "status" is ok, slow, full or down.
- "notices": short texts from the server operators. They may be about a server that is not in the list.

Rules:
1. Answer with every server of the list, in the same order, and no other server.
2. Copy edge, status and response_ms exactly. Never compute or invent a number.
3. If a notice says that a listed server will stop, restart or be switched off, set its status to "going_down" and copy the \
seconds from the notice to down_in_s (null if the notice gives no time). A server that is already "down" stays "down".
4. A notice that only names a server, without saying that it will stop, changes nothing.
5. down_in_s is null for every other server.
6. alert, the first one that is true: "no_good_server" if no server in your answer has status ok; "server_down" if one is \
down; "maintenance" if one is going_down; otherwise "none".
7. reason: at most 20 words, plain English.

Answer with one JSON object only, with exactly these keys:
{"servers": [{"edge": string, "status": "ok" | "slow" | "full" | "down" | "going_down", "response_ms": number or null, \
"down_in_s": number or null}], "alert": "none" | "maintenance" | "server_down" | "no_good_server", "reason": string}

Example message:
{"for_area": "E-H", "servers": [{"edge": "E-04", "role": "stay", "load": 0.41, "response_ms": 61.2, "status": "ok"}, \
{"edge": "E-H", "role": "next", "load": 0.9, "response_ms": 300.8, "status": "slow"}, {"edge": "E-08", "role": \
"neighbour", "load": 0.06, "response_ms": 41.9, "status": "ok"}], "notices": ["E-08 restarts for maintenance in 120 seconds."]}
Example answer:
{"servers": [{"edge": "E-04", "status": "ok", "response_ms": 61.2, "down_in_s": null}, {"edge": "E-H", "status": "slow", \
"response_ms": 300.8, "down_in_s": null}, {"edge": "E-08", "status": "going_down", "response_ms": 41.9, "down_in_s": 120}], \
"alert": "maintenance", "reason": "E-08 restarts in 120 s; E-H is slow; E-04 can keep the AI."}"""


# --- notices ---------------------------------------------------------------------------------------------------
class Notice(NamedTuple):
    """One notice with its meaning. The model only gets the text; the meaning is the right answer of the test."""
    text: str
    edge: str
    stops: bool                                            # the server will stop
    down_in_s: float | None                                # seconds until then, None if it does not stop or gives no time


def load_notices(edge: str, path: Path | str = NOTICES_FILE) -> list[Notice]:
    """The texts of configs/notices.json, written for one server."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))["examples"]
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
    """What the model sees: the message without the trip name and second."""
    return {k: v for k, v in msg.items() if k not in ("trip_id", "t_trip_s")}


# --- the rules as code -----------------------------------------------------------------------------------------
def alert_of(servers: list[dict]) -> str:
    """The most serious alert of these servers."""
    have = {s["status"] for s in servers}
    if "ok" not in have:
        return "no_good_server"
    return "server_down" if "down" in have else "maintenance" if "going_down" in have else "none"


def reference(msg: dict) -> dict:
    """The answer of the rules as code, used when the agent's answer is rejected or late: everything copied, the notices
    not read."""
    servers = [{"edge": s["edge"], "status": s["status"], "response_ms": s["response_ms"], "down_in_s": None}
               for s in msg["servers"]]
    return {"servers": servers, "alert": alert_of(servers), "reason": ""}


def right_answer(msg: dict, notices: list[Notice]) -> dict:
    """The answer a perfect agent gives: the rules, and the notices with their stored meaning. Two notices that stop the
    same server: the earlier one counts."""
    out = reference(msg)
    for s in out["servers"]:
        stops = [n for n in notices if n.stops and n.edge == s["edge"]]
        if stops and s["status"] != "down":
            s["status"] = "going_down"
            s["down_in_s"] = min((n.down_in_s for n in stops if n.down_in_s is not None), default=None)
    return {**out, "alert": alert_of(out["servers"])}


# --- the safety check ------------------------------------------------------------------------------------------
def _types(ans: dict) -> list[str]:
    """Problems with fields and types, checked before anything else (a wrong type must not crash the check)."""
    bad = []
    if not isinstance(ans["servers"], list) or not all(isinstance(s, dict) for s in ans["servers"]):
        bad.append("bad:servers")
    else:
        for s in ans["servers"]:
            bad += [f"missing:{k}" for k in SERVER_FIELDS if k not in s]
            if not isinstance(s.get("edge", ""), str):
                bad.append("bad:edge")
            if not (isinstance(s.get("status", "ok"), str) and s.get("status", "ok") in STATUS):
                bad.append("bad:status")
            bad += [f"bad:{k}" for k in ("response_ms", "down_in_s") if not (s.get(k) is None or _is_num(s[k]))]
    if not (isinstance(ans["alert"], str) and ans["alert"] in ALERTS):
        bad.append("bad:alert")
    if not isinstance(ans["reason"], str) or len(ans["reason"].split()) > MAX_REASON_WORDS:
        bad.append("bad:reason")
    return list(dict.fromkeys(bad))


def check(text: str, msg: dict) -> tuple[dict | None, list[str]]:
    """The safety check of one answer. Returns the answer if it passes, else None, and the list of problems:
      not_json, missing:<field>, bad:<field>   the format and the type of each field
      wrong_servers                            a server is missing, added or named twice
      changed:response_ms, changed:status      not the value of the message (only "going_down" may replace a status)
      no_notice                                going_down for a server that no notice names, or that is already down
      bad:down_in_s                            not a number of a notice that names this server; no number although that notice has one;
                                               or a number for a server that is not going down
      bad:alert                                not the alert that follows from the servers of the answer
    It cannot see that a notice was not understood: a server that stays "ok" although a notice stops it passes, and so does
    "going_down" for a harmless notice. The tests count that with right_answer()."""
    ans = parse(text)
    if ans is None:
        return None, ["not_json"]
    problems = [f"missing:{f}" for f in FIELDS if f not in ans] or _types(ans)
    if problems:
        return None, problems
    given = {s["edge"]: s for s in ans["servers"]}
    if len(ans["servers"]) != len(msg["servers"]) or set(given) != {s["edge"] for s in msg["servers"]}:
        return None, ["wrong_servers"]

    for tool in msg["servers"]:
        s = given[tool["edge"]]
        ms, want = s["response_ms"], tool["response_ms"]
        if (ms is None) != (want is None) or (ms is not None and abs(ms - want) > TOLERANCE_MS):
            problems.append("changed:response_ms")
        about = [n for n in msg["notices"] if names(n, tool["edge"])]
        if s["status"] == "going_down":
            if not about or tool["status"] == "down":
                problems.append("no_notice")
            said = set().union(*map(numbers, about)) if about else set()
            if (s["down_in_s"] is None and said) or (s["down_in_s"] is not None and float(s["down_in_s"]) not in said):
                problems.append("bad:down_in_s")
        else:
            if s["status"] != tool["status"]:
                problems.append("changed:status")
            if s["down_in_s"] is not None:
                problems.append("bad:down_in_s")
    if ans["alert"] != alert_of(ans["servers"]):
        problems.append("bad:alert")
    if problems:
        return None, list(dict.fromkeys(problems))
    return {**ans, "servers": [given[s["edge"]] for s in msg["servers"]]}, []
