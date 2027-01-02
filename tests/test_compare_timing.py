"""Unit tests for scripts/sim/compare_timing.py (Phase 5 task 7, #116).

    python -m unittest discover tests
"""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "sim"))
import compare_timing as ct  # noqa: E402

MAIN = {"case": "runs", "ai_ms": 30, "rtt_per_area_ms": 10, "prep_s": 20, "switch_s": 1}
PLANS = ct.plans([5, 10, 20, 30], MAIN)


def table(once, wait):
    """Cost per trip of starting at once and of waiting."""
    return pd.DataFrame([{**ct.Plan("always", s)._asdict(), "trip_id": f"t{i}", "repeat": 1, "cost": x}
                         for s, xs in (("once", once), ("wait", wait)) for i, x in enumerate(xs)])


class Plans(unittest.TestCase):
    def test_every_play_once(self):
        self.assertEqual(len(PLANS), len(set(PLANS)))

    def test_waiting_and_at_once_have_the_same_settings(self):
        once, wait = ({p._replace(start="") for p in PLANS if p.start == s} for s in ("once", "wait"))
        self.assertEqual(once, wait)

    def test_every_preparation_time_with_every_failure(self):
        got = {(p.prep_s, p.failure) for p in PLANS if p == ct.Plan(p.method, p.start, p.failure, prep_s=p.prep_s)}
        self.assertEqual(got, {(t, f) for t in (5, 10, 20, 30) for f in ("none", "current", "target")})


class Tables(unittest.TestCase):
    def test_cost_with_the_weights_of_0019(self):
        t = pd.DataFrame([{"interruption_s": 2, "wasted": 3, "moves": 4, "over_30_10": 5, "over_8_5": 99}])
        cfg = {"weights": {"interruption_s": 10, "over_limit_s": 3, "wasted": 1, "moves": 0.5},
               "weights_check": {"interruption_s": 100, "over_limit_s": 10, "wasted": 1, "moves": 0.5}}
        out = ct.add_cost(t, MAIN, cfg).iloc[0]
        self.assertEqual((out.cost, out.cost_check), (40, 255))

    def test_difference_is_wait_minus_at_once(self):
        d = ct.differences(table([5, 6, 7], [7, 8, 9]), ["cost"], draws=200).iloc[0]
        self.assertTrue(np.allclose([d.cost, d.cost_low, d.cost_high], 2))

    def test_interval_around_the_average(self):
        d = ct.differences(table([0] * 20, [-1, 3] * 10), ["cost"], draws=500).iloc[0]
        self.assertAlmostEqual(d.cost, 1)
        self.assertTrue(-1 < d.cost_low < 1 < d.cost_high < 3)


if __name__ == "__main__":
    unittest.main()
