"""One preparation of the AI on a new edge server, on the simulation clock (Phase 5 task 3, #112, decision 0020).

    preparing -> ready -> used         the AI switched to it
    preparing / ready -> failed        the preparation or its server failed
    preparing / ready -> cancelled     no longer needed
    ready -> preparing                 the patient history is copied again (task 4)

The steps pull, load, start the GPU, warm up and copy the patient history have one total time until the Docker test
gives a time per step (0020). The time is always the same, or varies around its average (prep_spread in
configs/trigger.json). Values: configs/preparation.json.

    from mediedge import preparation as pr
    work_s, fail_after_s = pr.draw("offpeak-s1-amb01", 1, "E-02", 1, prep_s=20, spread=0.2, cfg=pr.load_config())
    p = pr.Preparation("E-02", start_s=100, work_s=work_s, fail_after_s=fail_after_s)
    p.update(110)                                             # "preparing"
"""
from __future__ import annotations

import json
import zlib
from pathlib import Path

import numpy as np

from mediedge.config import REPO_ROOT

CONFIG_FILE = REPO_ROOT / "configs" / "preparation.json"
ENDED = ("used", "failed", "cancelled")


def load_config(path: Path | str = CONFIG_FILE) -> dict:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    cfg = {k: v for k, v in raw.items() if not k.startswith("_")}
    missing = {"seed", "fail_share", "max_tries", "copy_again_s"} - set(cfg)
    if missing:
        raise ValueError(f"{path}: missing {sorted(missing)}")
    if not 0 <= cfg["fail_share"] <= 1 or cfg["max_tries"] < 1 or cfg["copy_again_s"] < 1:
        raise ValueError(f"{path}: fail_share must be from 0 to 1, max_tries and copy_again_s 1 or more")
    return cfg


def draw(trip_id: str, repeat: int, edge: str, attempt: int, prep_s: float, spread: float,
         cfg: dict) -> tuple[int, int | None]:
    """(whole seconds this preparation takes, seconds after which it fails or None). Normal distribution around prep_s
    with standard deviation spread x prep_s, at least 1 s. It does not depend on the start, so every timing rule meets
    the same times."""
    rng = np.random.default_rng([cfg["seed"], repeat, attempt, zlib.crc32(trip_id.encode()), zlib.crc32(edge.encode())])
    z, fails, moment = rng.standard_normal(), rng.random() < cfg["fail_share"], rng.random()
    work_s = max(1, int(np.ceil(prep_s * (1 + spread * z))))
    return work_s, int(moment * work_s) if fails else None


class Preparation:
    def __init__(self, edge: str, start_s: int, work_s: int, fail_after_s: int | None = None):
        if work_s < 1:
            raise ValueError("work_s must be 1 or more")
        self.edge, self.start_s, self.state = edge, start_s, "preparing"
        self.ready_at = start_s + work_s
        self.fail_at = None if fail_after_s is None else start_s + fail_after_s

    def update(self, t: int) -> str:
        """The state at second t."""
        if self.state == "preparing":
            if self.fail_at is not None and t >= self.fail_at:
                self.state = "failed"
            elif t >= self.ready_at:
                self.state = "ready"
        return self.state

    def copy_again(self, t: int, seconds: int) -> None:
        if self.state != "ready":
            raise ValueError(f"cannot copy the history again: {self.state}")
        self.state, self.ready_at, self.fail_at = "preparing", t + seconds, None

    def end(self, how: str) -> None:
        """used (only when ready), failed or cancelled. An ended preparation does not change again."""
        if how not in ENDED:
            raise ValueError(f"how must be one of {ENDED}")
        if self.state in ENDED or (how == "used" and self.state != "ready"):
            raise ValueError(f"cannot go from {self.state} to {how}")
        self.state = how
