"""The sample patient: readings, warnings and the AI helper's answers.

NOT medical software. The readings are made up by simple rules, the warnings are two fixed limits, and the answers are
fixed texts of the prototype. The real medical AI is a third-party model (docs/architecture), not part of this project.
"""
from __future__ import annotations

import math
import re

OXYGEN_LOW, HEART_HIGH = 90, 130            # warning limits of the prototype
WORSE_FROM = 0.35                           # the patient gets worse after this share of the trip
START = {"heart": 112, "oxygen": 96, "pressure": "138/86", "breathing": 22}


def next_reading(prev: dict, t: int, trip_s: int, oxygen_sensor: bool, treated: bool) -> dict:
    """The reading at second t from the one before. Without the oxygen sensor the heartbeat shows the problem."""
    r = {**prev, "oxygen": prev["oxygen"] if oxygen_sensor else None}
    worse = t >= WORSE_FROM * trip_s and not treated
    if oxygen_sensor:
        r["heart"] = round((104 if treated else 112) + 3 * math.sin(t / 9))
        if worse and t % 2 == 0:
            r["oxygen"] = max(84, prev["oxygen"] - 1)
        elif treated and t % 3 == 0:
            r["oxygen"] = min(95, prev["oxygen"] + 1)
    elif worse:
        r["heart"] = min(138, prev["heart"] + 2)
    elif treated:
        r["heart"] = max(108, prev["heart"] - 1)
    return r


def warning(r: dict) -> tuple[str, int] | None:
    if r["oxygen"] is not None and r["oxygen"] < OXYGEN_LOW:
        return "oxygen", r["oxygen"]
    return ("heart", r["heart"]) if r["heart"] >= HEART_HIGH else None


ANSWERS = (("ai_a2", r"heart|attack|හෘද|மாரடை"), ("ai_a3", r"hospital|රෝහල|மருத்துவ"),
           ("ai_a1", r"\bnext\b|what should i|කළ යුත්තේ|அடுத்து"))


def answer(question: str) -> str:
    """The key of a fixed answer (js/i18n.js has the texts in three languages). ai_a0 = cannot answer safely."""
    return next((key for key, words in ANSWERS if re.search(words, question.lower())), "ai_a0")
