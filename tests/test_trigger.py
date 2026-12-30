"""Unit tests for src/mediedge/trigger.py (Phase 5 task 2, decision 0020).

    python -m unittest discover tests
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mediedge import trigger  # noqa: E402

CFG = {"margin_s": 10, "sure": 0.95, "prep_spread": 0.0, "horizon_s": 60, "min_prob": 0.60}


class Timing(unittest.TestCase):
    def test_starts_at_preparation_time_plus_margin(self):
        self.assertEqual(trigger.decide(20.1, 10, CFG), (False, "too_early"))
        self.assertEqual(trigger.decide(20.0, 10, CFG), (True, "in_time_window"))

    def test_starts_at_once_when_less_time_is_left(self):
        self.assertEqual(trigger.decide(3.0, 30, CFG), (True, "in_time_window"))

    def test_already_in_the_area_starts_whatever_the_probability(self):
        for p in (None, 0.0, 0.3, 0.9, float("nan")):
            self.assertEqual(trigger.decide(0, 30, CFG, prob=p), (True, "already_there"))
        self.assertTrue(trigger.start_now([0.0], 30, CFG, [0.0])[0])
        self.assertEqual(trigger.decide(0.1, 30, CFG, prob=0.3), (False, "low_prob"))      # not there yet

    def test_never_earlier_than_the_horizon(self):
        self.assertEqual(trigger.start_limit_s(55, CFG), 60)
        self.assertFalse(trigger.decide(61, 55, CFG)[0])

    def test_varying_preparation_time_starts_earlier(self):
        cfg = CFG | {"prep_spread": 0.20}
        self.assertAlmostEqual(trigger.planned_prep_s(10, cfg), 13.29, places=2)      # 10 x (1 + 1.645 x 0.2)
        self.assertFalse(trigger.decide(22, 10, CFG)[0])
        self.assertTrue(trigger.decide(22, 10, cfg)[0])

    def test_planned_time_covers_the_wanted_share(self):
        cfg = CFG | {"prep_spread": 0.20}
        times = np.random.default_rng(1).normal(20, 0.20 * 20, 100_000)
        self.assertAlmostEqual((times <= trigger.planned_prep_s(20, cfg)).mean(), 0.95, places=2)


class Prediction(unittest.TestCase):
    def test_waits_without_a_time(self):
        for none in (None, float("nan")):
            self.assertEqual(trigger.decide(none, 10, CFG, prob=0.9), (False, "no_time"))

    def test_probability_limit(self):
        self.assertEqual(trigger.decide(5, 10, CFG, prob=0.59), (False, "low_prob"))
        self.assertEqual(trigger.decide(5, 10, CFG, prob=float("nan")), (False, "low_prob"))
        self.assertTrue(trigger.decide(5, 10, CFG, prob=0.60)[0])
        self.assertTrue(trigger.decide(5, 10, CFG)[0])                    # a method without a probability

    def test_many_seconds_give_the_same_answer_as_one(self):
        t = [None, 0, 5, 19.9, 20, 20.1, 60, 90]
        for p in (0.3, 0.6, 1.0):
            many = trigger.start_now(np.array(t, dtype=float), 10, CFG, [p] * len(t))
            self.assertEqual(many.tolist(), [trigger.decide(x, 10, CFG, p)[0] for x in t])


class Config(unittest.TestCase):
    def test_file_has_the_values_of_0020(self):
        self.assertEqual(trigger.load_config(), CFG)

    def test_bad_values_are_refused(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "t.json"
            for bad in ({"margin_s": -1}, {"sure": 1.0}, {"min_prob": 1.2}, {"horizon_s": 0}, {"prep_spread": -0.1}):
                f.write_text(json.dumps(CFG | bad))
                with self.assertRaises(ValueError):
                    trigger.load_config(f)
            f.write_text(json.dumps({"margin_s": 10}))
            with self.assertRaises(ValueError):
                trigger.load_config(f)

    def test_preparation_time_must_be_positive(self):
        with self.assertRaises(ValueError):
            trigger.decide(5, 0, CFG)


if __name__ == "__main__":
    unittest.main()
