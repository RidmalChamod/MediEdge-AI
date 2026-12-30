"""Timing trigger: when should the preparation of the chosen edge server start? (Phase 5 task 2, decision 0020)

Start when the predicted time to the move <= preparation time + margin; at once if less time is left. Wait when the
prediction is not sure enough or has no time (a PREPARE without a time is rarely followed by a move, review of #98).
Values: configs/trigger.json.

The time is the time to the chosen server (`needed_in_s` of the Choice table, phase-4.md), not to the next tower site.
The trigger only looks at one second. It does not know which server was chosen or what is already being prepared: the
preparation steps and the safety check (tasks 3 and 5) do that.

    from mediedge import trigger
    cfg = trigger.load_config()
    trigger.decide(needed_in_s=18.0, prep_s=10, cfg=cfg, prob=0.8)      # (True, "in_time_window")
"""
from __future__ import annotations

import json
from pathlib import Path
from statistics import NormalDist

import numpy as np

from mediedge.config import REPO_ROOT

CONFIG_FILE = REPO_ROOT / "configs" / "trigger.json"


def load_config(path: Path | str = CONFIG_FILE) -> dict:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    cfg = {k: v for k, v in raw.items() if not k.startswith("_")}
    missing = {"margin_s", "sure", "prep_spread", "horizon_s", "min_prob"} - set(cfg)
    if missing:
        raise ValueError(f"{path}: missing {sorted(missing)}")
    if cfg["margin_s"] < 0 or cfg["prep_spread"] < 0 or cfg["horizon_s"] <= 0:
        raise ValueError(f"{path}: margin_s and prep_spread must be 0 or more, horizon_s above 0")
    if not 0.5 <= cfg["sure"] < 1 or not 0 <= cfg["min_prob"] <= 1:
        raise ValueError(f"{path}: sure must be from 0.5 to below 1, min_prob from 0 to 1")
    return cfg


def planned_prep_s(prep_s: float, cfg: dict) -> float:
    """The time the preparation stays under in `sure` of the cases (normal distribution around the average prep_s)."""
    if not prep_s > 0:
        raise ValueError("prep_s must be above 0")
    return prep_s * (1 + NormalDist().inv_cdf(cfg["sure"]) * cfg["prep_spread"])


def start_limit_s(prep_s: float, cfg: dict) -> float:
    """Start when the move is predicted within this many seconds."""
    return min(planned_prep_s(prep_s, cfg) + cfg["margin_s"], cfg["horizon_s"])


def start_now(needed_in_s, prep_s: float, cfg: dict, prob=None) -> np.ndarray:
    """True where a preparation should start, for many seconds together. NaN = no predicted time = wait.
    prob=None: the method gives no probability, so it is not checked; a NaN probability means wait."""
    ok = np.asarray(needed_in_s, dtype=float) <= start_limit_s(prep_s, cfg)          # False for NaN
    if prob is not None:
        ok = ok & (np.asarray(prob, dtype=float) >= cfg["min_prob"])
    return ok


def decide(needed_in_s: float | None, prep_s: float, cfg: dict, prob: float | None = None) -> tuple[bool, str]:
    """(start?, reason) for one second. The reason is for the `reason` column of the Action table:
    no_time, low_prob, too_early or in_time_window."""
    if needed_in_s is None or np.isnan(needed_in_s):
        return False, "no_time"
    if prob is not None and not prob >= cfg["min_prob"]:
        return False, "low_prob"
    if not start_now(needed_in_s, prep_s, cfg):
        return False, "too_early"
    return True, "in_time_window"
