"""Network Agent: messages, instructions and the check of its answers (Phase 6 task 2, first model test; format proposed
in #126).

The Network Agent answers one question for the Coordinator: which edge server area comes next, when, and how sure are
we? It reads the output of its two tools (the road graph and the HMM) for one second and answers in a fixed JSON format.
It never invents a number: every number in its answer is copied from the tool named in `source`, so code can check it.

    message(row, flags)   the input of one decision, from the prediction columns of data.md §11
    trip_flags(trip)      flags computed by code (small models are weak at comparing numbers)
    reference(message)    the answer the rules below give, written as code: what a perfect agent would say
    check(text, message)  the safety check of the answer: (answer or None, list of problems)
    SYSTEM_PROMPT         the instructions for the model
    ANSWER_SCHEMA         the JSON format, for models that can be held to a schema (Ollama `format`)
"""
from __future__ import annotations

import json
import math

import numpy as np
import pandas as pd

MIN_PROB = 0.6                      # PREPARE tier (v3, 0017): below it the agent does not name a server
STANDBY = 0.2                       # below it the HMM only monitors (v3): its next server is not shown at all
SOURCES = ("both", "road_graph", "hmm", "none")
ALERTS = ("none", "off_route", "low_confidence")
FIELDS = ("next_edge", "in_s", "prob", "stay_s", "stay_open", "source", "alert", "reason")
TOLERANCE = {"time": 0.051, "prob": 0.0051}   # numbers are sent rounded: times to 0.1 s, probabilities to 0.01
MAX_REASON_WORDS = 20

ANSWER_SCHEMA = {
    "type": "object",
    "properties": {
        "next_edge": {"type": ["string", "null"]},
        "in_s": {"type": ["number", "null"]},
        "prob": {"type": ["number", "null"]},
        "stay_s": {"type": ["number", "null"]},
        "stay_open": {"type": "boolean"},
        "source": {"type": "string", "enum": list(SOURCES)},
        "alert": {"type": "string", "enum": list(ALERTS)},
        "reason": {"type": "string"},
    },
    "required": list(FIELDS),
}

SYSTEM_PROMPT = """You are the Network Agent of an ambulance edge-AI system. An AI service for the patient runs on an edge \
server near the ambulance. As the ambulance drives, it enters the area of another edge server. You tell the Coordinator \
which edge server area comes next, in how many seconds, and how sure that is. You do not choose a server.

You get one JSON message with the answers of two tools:
- "road_graph": the planned route to the hospital. Good while the ambulance follows the route. Its probability is always 1.
- "hmm": a probability model that also uses the radio signals. "edge_prob" is how sure it is (only shown from 0.2).
A tool with no prediction is null. "flags" are computed for you:
- "tools_agree": both tools name the same next edge server.
- "road_graph_right_last_move": the road graph named the last move correctly (false = the ambulance may have left the planned route; null = no move yet).
- "road_graph_names_server_just_left": the road graph names the edge server the ambulance has just left (it is behind).

Rules:
1. Both tools name the same next_edge: follow it. source "both", in_s and stay_s from road_graph, prob = hmm edge_prob.
2. The tools name different servers: if road_graph_right_last_move is false, follow the hmm with alert "off_route"; \
else if road_graph_names_server_just_left is true, follow the hmm (alert "none"); otherwise follow the road_graph.
3. Only one tool has a prediction: follow that tool.
4. No tool has a prediction: next_edge null, in_s null, prob null, stay_s null, stay_open false, source "none".
5. When you follow the road_graph, prob is 1.0. When you follow the hmm, prob is its edge_prob.
6. If the hmm is followed and its edge_prob is below 0.6: next_edge null, in_s null, stay_s null, stay_open false, \
keep prob and source "hmm", alert "low_confidence".
7. Copy every number exactly from the tool you follow. Never compute or invent a number.
8. alert is "none" unless rule 2 or rule 6 says otherwise.
9. reason: at most 20 words, plain English.

Answer with one JSON object only, with exactly these keys:
{"next_edge": string or null, "in_s": number or null, "prob": number or null, "stay_s": number or null, \
"stay_open": true or false, "source": "both" | "road_graph" | "hmm" | "none", "alert": "none" | "off_route" | \
"low_confidence", "reason": string}

Example message:
{"now": {"site": "M18", "edge": "E-04", "sinr_db": 11.8}, "road_graph": {"next_edge": "E-H", "in_s": 41.1, "stay_s": 59.8, \
"stay_open": true}, "hmm": {"next_edge": "E-H", "edge_prob": 0.98, "tier": "PREPARE", "in_s": 41.1, "stay_s": 59.8, \
"stay_open": true}, "flags": {"tools_agree": true, "road_graph_right_last_move": true, "road_graph_names_server_just_left": false, \
"seconds_since_last_move": 23}}
Example answer:
{"next_edge": "E-H", "in_s": 41.1, "prob": 0.98, "stay_s": 59.8, "stay_open": true, "source": "both", "alert": "none", \
"reason": "Road graph and HMM agree: hospital area in about 41 s."}"""


# --- messages --------------------------------------------------------------------------------------------------
def _num(x, digits: int):
    """A finite number rounded, or None."""
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return round(x, digits) if math.isfinite(x) else None


def _true(x) -> bool:
    """True only for a real True (also numpy's); NaN and missing are False."""
    return isinstance(x, (bool, np.bool_)) and bool(x)


def _edge(x):
    return x if isinstance(x, str) and x else None


def tool_view(row, tool: str) -> dict | None:
    """The answer of one tool at one second, or None if it predicts nothing. tool: "road" or "hmm" (column suffix)."""
    edge = _edge(row.get(f"pred_next_edge_{tool}"))
    if edge is None:
        return None
    view = {"next_edge": edge, "in_s": _num(row.get(f"pred_next_edge_in_s_{tool}"), 1),
            "stay_s": _num(row.get(f"stay_s_{tool}"), 1), "stay_open": _true(row.get(f"stay_open_{tool}"))}
    if tool == "hmm":
        prob = _num(row.get("pred_edge_prob"), 2)
        if prob is None or prob < STANDBY:                 # "monitor": not a prediction
            return None
        view = {"next_edge": edge, "edge_prob": prob, "tier": edge_tier(prob),
                **{k: view[k] for k in ("in_s", "stay_s", "stay_open")}}
    return view


def edge_tier(prob: float) -> str:
    """The v3 tiers for the next edge server. The HMM file's own `tier` is for the next site, which is often in the
    same edge group, so it is not used here."""
    return "PREPARE" if prob >= MIN_PROB else "STANDBY"


def trip_flags(trip: pd.DataFrame, lookback_s: int = 60) -> pd.DataFrame:
    """Per second of one trip (sorted by t_trip_s, columns cur_edge and pred_next_edge_road): seconds since the last
    change of edge server, whether the road graph named it (its last prediction in the lookback_s seconds before), and
    whether the road graph now names the server the ambulance has just left (it is behind; the waste of EXP-011)."""
    t = trip.t_trip_s.to_numpy(dtype=int)
    cur = trip.cur_edge.to_numpy(dtype=object)
    road = trip.pred_next_edge_road.to_numpy(dtype=object)
    since = np.full(len(t), np.nan)
    right = np.full(len(t), None, dtype=object)
    behind = np.zeros(len(t), dtype=bool)
    last, verdict, left = None, None, None
    for i in range(len(t)):
        if i > 0 and cur[i] != cur[i - 1]:
            last, left = t[i], cur[i - 1]
            said = [road[j] for j in range(i - 1, -1, -1) if t[j] >= last - lookback_s and _edge(road[j])][:1]
            verdict = bool(said and said[0] == cur[i])
        if last is not None:
            since[i], right[i] = t[i] - last, verdict
        behind[i] = left is not None and _edge(road[i]) == left
    return pd.DataFrame({"seconds_since_last_move": since, "road_graph_right_last_move": right,
                         "road_graph_names_server_just_left": behind}, index=trip.index)


def message(row) -> dict:
    """The input of one decision. row: one second with the columns of data.md §11 (suffix _road / _hmm), cur_site,
    cur_edge, sinr_db and the trip_flags columns."""
    road, hmm = tool_view(row, "road"), tool_view(row, "hmm")
    since = _num(row.get("seconds_since_last_move"), 0)
    right = row.get("road_graph_right_last_move")
    return {
        "trip_id": row["trip_id"], "t_trip_s": int(row["t_trip_s"]),
        "now": {"site": row.get("cur_site"), "edge": row.get("cur_edge"), "sinr_db": _num(row.get("sinr_db"), 1)},
        "road_graph": road, "hmm": hmm,
        "flags": {"tools_agree": bool(road and hmm and road["next_edge"] == hmm["next_edge"]),
                  "road_graph_right_last_move": None if right is None or pd.isna(right) else bool(right),
                  "road_graph_names_server_just_left": bool(road) and _true(row.get("road_graph_names_server_just_left")),
                  "seconds_since_last_move": None if since is None else int(since)},
    }


def model_view(msg: dict) -> dict:
    """What the model sees: the message without the trip name and second."""
    return {k: v for k, v in msg.items() if k not in ("trip_id", "t_trip_s")}


# --- the rules as code -----------------------------------------------------------------------------------------
def _answer(tool: dict | None, source: str, prob, alert: str = "none", **extra) -> dict:
    if tool is None:
        return {"next_edge": None, "in_s": None, "prob": None, "stay_s": None, "stay_open": False, "source": "none",
                "alert": "none", "reason": ""}
    return {"next_edge": tool["next_edge"], "in_s": tool["in_s"], "prob": prob, "stay_s": tool["stay_s"],
            "stay_open": tool["stay_open"], "source": source, "alert": alert, "reason": "", **extra}


def reference(msg: dict) -> dict:
    """The answer the rules of SYSTEM_PROMPT give."""
    road, hmm, flags = msg["road_graph"], msg["hmm"], msg["flags"]
    if road and hmm and road["next_edge"] == hmm["next_edge"]:
        return _answer(road, "both", hmm["edge_prob"])
    if road and hmm:
        off_route = flags["road_graph_right_last_move"] is False
        use_hmm = off_route or bool(flags.get("road_graph_names_server_just_left"))
    else:
        use_hmm = hmm is not None
    if not road and not hmm:
        return _answer(None, "none", None)
    if not use_hmm:
        return _answer(road, "road_graph", 1.0)
    prob = hmm["edge_prob"]
    if prob is not None and prob < MIN_PROB:
        return {"next_edge": None, "in_s": None, "prob": prob, "stay_s": None, "stay_open": False, "source": "hmm",
                "alert": "low_confidence", "reason": ""}
    return _answer(hmm, "hmm", prob, "off_route" if road and off_route else "none")


# --- the safety check ------------------------------------------------------------------------------------------
def _is_num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _same(a, b, kind: str = "time") -> bool:
    if a is None or b is None:
        return a is None and b is None
    return _is_num(a) and abs(float(a) - float(b)) <= TOLERANCE[kind]


def parse(text: str) -> dict | None:
    """The JSON object in the model's answer (also when it wrote text around it), or None."""
    try:
        out = json.loads(text)
    except (TypeError, json.JSONDecodeError):
        start, end = (text or "").find("{"), (text or "").rfind("}")
        if start < 0 or end <= start:
            return None
        try:
            out = json.loads(text[start:end + 1])
        except json.JSONDecodeError:
            return None
    return out if isinstance(out, dict) else None


def _types(ans: dict) -> list[str]:
    """Problems with the type of each field, checked before anything else (a list or an object must not crash the
    check)."""
    bad = []
    if not (ans["next_edge"] is None or isinstance(ans["next_edge"], str)):
        bad.append("next_edge")
    bad += [k for k in ("in_s", "prob", "stay_s") if not (ans[k] is None or _is_num(ans[k]))]
    if not isinstance(ans["stay_open"], bool):
        bad.append("stay_open")
    bad += [k for k, allowed in (("source", SOURCES), ("alert", ALERTS)) if not (isinstance(ans[k], str) and ans[k] in allowed)]
    if not isinstance(ans["reason"], str) or len(ans["reason"].split()) > MAX_REASON_WORDS:
        bad.append("reason")
    return [f"bad:{k}" for k in bad]


def check(text: str, msg: dict) -> tuple[dict | None, list[str]]:
    """The safety check of one answer (format proposed in #126). Returns the answer if it passes, else None, and the
    list of problems. It checks what code can check, not whether the agent chose well:
      not_json, missing:<field>, bad:<field>   the format and the type of each field
      unknown_edge                             a server that no tool named
      bad:source                               "both" when the tools do not agree, or a tool that predicts nothing
      changed:<field>                          a number or stay_open not copied from the tool(s) in source
                                               ("both": times and stay_open from the road graph, prob from the HMM)
      dropped:prediction                       no server named, though a tool predicts one; allowed only for
                                               source "hmm" with edge_prob under 0.6 when the tools do not agree
      bad:alert                                off_route when the tools do not disagree; low_confidence only with
                                               such a dropped weak HMM, and that case needs it"""
    ans = parse(text)
    if ans is None:
        return None, ["not_json"]
    problems = [f"missing:{f}" for f in FIELDS if f not in ans]
    if problems:
        return None, problems
    problems = _types(ans)
    if problems:
        return None, problems

    road, hmm = msg["road_graph"], msg["hmm"]
    agree = bool(road and hmm and road["next_edge"] == hmm["next_edge"])
    disagree = bool(road and hmm) and not agree
    edge, source, alert = ans["next_edge"], ans["source"], ans["alert"]
    if edge is not None and edge not in {t["next_edge"] for t in (road, hmm) if t}:
        return None, ["unknown_edge"]

    if source == "none":
        if road or hmm:
            return None, ["dropped:prediction"]
        if edge is not None or any(ans[k] is not None for k in ("in_s", "prob", "stay_s")) or ans["stay_open"]:
            problems.append("changed:none")
        if alert != "none":
            problems.append("bad:alert")
        return (None, problems) if problems else (ans, [])

    tool = {"road_graph": road, "hmm": hmm, "both": road if agree else None}[source]
    if tool is None:
        return None, ["bad:source"]
    prob = hmm["edge_prob"] if source in ("both", "hmm") else 1.0

    if edge is None:                                       # only a weak HMM may be followed to "no server"
        weak = source == "hmm" and not agree and prob < MIN_PROB
        if not weak:
            return None, ["dropped:prediction"]
        if any(ans[k] is not None for k in ("in_s", "stay_s")) or ans["stay_open"]:
            problems.append("changed:none")
        if not _same(ans["prob"], prob, "prob"):
            problems.append("changed:prob")
        if alert != "low_confidence":
            problems.append("bad:alert")
        return (None, problems) if problems else (ans, [])

    if edge != tool["next_edge"]:
        problems.append("changed:next_edge")
    for k in ("in_s", "stay_s"):
        if not _same(ans[k], tool[k]):
            problems.append(f"changed:{k}")
    if ans["stay_open"] != tool["stay_open"]:
        problems.append("changed:stay_open")
    if not _same(ans["prob"], prob, "prob"):
        problems.append("changed:prob")
    if alert == "low_confidence" or (alert == "off_route" and not (disagree and source == "hmm")):
        problems.append("bad:alert")
    return (None, problems) if problems else (ans, [])
