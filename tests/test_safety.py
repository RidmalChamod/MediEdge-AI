"""Unit tests for src/mediedge/safety.py (Phase 5 task 5, #114): one for each rule of decision 0020.

    python -m unittest discover tests
"""
import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mediedge import safety  # noqa: E402

CFG = {"limit_rule": True, "ai_ms": 30, "rtt_per_area_ms": 10, "need_gpu_gb": None}
AREAS = {(a, b): abs("ABC".index(a) - "ABC".index(b)) for a in "ABC" for b in "ABC"}


def check(target="B", load=None, up=None, free=None, cfg=None, **kw):
    return safety.check_plan(target, "A", "B", load or {}, up or {}, free or {}, AREAS, 100, CFG | (cfg or {}), **kw)


class Check(unittest.TestCase):
    def test_a_good_plan(self):
        self.assertEqual(check(), "")

    def test_unknown_down_full(self):
        self.assertEqual(check("Z"), "unknown_server")
        self.assertEqual(check(up={"B": False}, free={"B": False}), "target_down")
        self.assertEqual(check(free={"B": False}), "target_full")

    def test_another_preparation(self):
        self.assertEqual(check(preparing="C"), "still_preparing")

    def test_gpu_memory_only_when_measured(self):
        self.assertEqual(check(free_gpu_gb={"B": 1}), "")
        self.assertEqual(check(free_gpu_gb={"B": 3}, cfg={"need_gpu_gb": 4}), "no_gpu_memory")
        self.assertEqual(check(free_gpu_gb={"B": 4}, cfg={"need_gpu_gb": 4}), "")

    def test_limit(self):
        # 30 ms / (1 - load): 0.5 -> 60 ms, 0.8 -> 150 ms; staying on A costs one area more (10 ms)
        self.assertEqual(check(load={"A": 0.5, "B": 0.8}), "over_limit")
        self.assertEqual(check(load={"A": 0.8, "B": 0.8}), "")        # both too slow: allowed
        self.assertEqual(check(load={"A": 0.5, "B": 0.5}), "")
        self.assertEqual(check(load={"A": 0.5, "B": 0.8}, cfg={"limit_rule": False}), "")
        self.assertEqual(check(load={"A": 0.5, "B": 0.8}, up={"A": False}), "")     # staying is not possible

    def test_limit_counts_the_extra_delay(self):
        # load 2/3 -> 90 ms: fine without, 100 ms with one area more
        self.assertEqual(check(load={"A": 0.69, "B": 0.8}), "")       # A: 96.8 + 10 ms, also over
        self.assertEqual(check(load={"A": 0.66, "B": 0.8}), "over_limit")           # A: 88.2 + 10 ms


class Cancel(unittest.TestCase):
    def run_rule(self, n, choice="B", no_view=False, cur="A", up=None, free=None, needed=False):
        rule = safety.CancelRule(5, 5)
        return [rule.step("B", choice, no_view, cur, up or {}, free or {}, needed) for _ in range(n)]

    def test_kept_while_it_is_the_choice(self):
        self.assertEqual(set(self.run_rule(100)), {None})

    def test_down_at_once_full_after_5_s(self):
        self.assertEqual(self.run_rule(1, up={"B": False}, free={"B": False}), ["target_down"])
        self.assertEqual(self.run_rule(5, free={"B": False}), [None] * 4 + ["target_full"])

    def test_short_full_moments_do_not_add_up(self):
        rule = safety.CancelRule(5, 5)
        for _ in range(4):
            got = [rule.step("B", "B", False, "A", {}, {"B": f}) for f in (False, False, False, True)]
            self.assertEqual(got, [None] * 4)

    def test_other_choice_or_stay_after_5_s(self):
        for choice in ("C", None):
            self.assertEqual(self.run_rule(5, choice), [None] * 4 + ["choice_changed"])

    def test_no_prediction_only_after_60_s(self):
        self.assertEqual(self.run_rule(61, None, no_view=True), [None] * 60 + ["not_predicted"])

    def test_ambulance_already_in_the_area_of_the_other_choice(self):
        self.assertEqual(self.run_rule(1, "C", cur="C"), ["already_elsewhere"])
        rule = safety.CancelRule(5, 5)                            # a late move to a neighbour of the area
        self.assertEqual(rule.step("B", "D", False, "C", {}, {}, late=True), "already_elsewhere")
        self.assertIsNone(safety.CancelRule(5, 5).step("B", None, False, "C", {}, {}, late=True))   # stay

    def test_needed_after_a_failure(self):
        self.assertEqual(set(self.run_rule(100, "C", cur="C", needed=True)), {None})
        self.assertEqual(self.run_rule(1, up={"B": False}, needed=True), ["target_down"])


class Backup(unittest.TestCase):
    def test_lowest_load_that_is_free(self):
        near = {"B": ["A", "C", "D"]}
        load = {"A": 0.1, "B": 0.7, "C": 0.5, "D": 0.2}
        self.assertEqual(safety.backup_server("A", "B", near, load, {"D": False}), "C")
        self.assertEqual(safety.backup_server("A", "B", near, load, {"C": False, "D": False}), "B")
        self.assertIsNone(safety.backup_server("A", "B", near, load, {e: False for e in "BCD"}))


class Failure(unittest.TestCase):
    trip = pd.DataFrame({"trip_id": "x", "t_trip_s": range(200), "cur_edge": ["A"] * 100 + ["B"] * 100})

    def test_current(self):
        for r in range(1, 30):
            edge, t = safety.draw_failure(self.trip, r, "current", 1)
            self.assertEqual(edge, "A" if t < 100 else "B")

    def test_target_in_the_60_s_before_the_move(self):
        got = [safety.draw_failure(self.trip, r, "target", 1) for r in range(1, 200)]
        self.assertEqual({e for e, _ in got}, {"B"})
        self.assertEqual((min(t for _, t in got) >= 40, max(t for _, t in got) <= 99), (True, True))
        self.assertIsNone(safety.draw_failure(self.trip[:100], 1, "target", 1))

    def test_same_seed_same_failure(self):
        self.assertEqual(*(safety.draw_failure(self.trip, 3, "current", 1) for _ in range(2)))

    def test_down_until_the_end(self):
        state = pd.DataFrame([{"t_trip_s": t, "edge_id": e, "up": True} for t in range(5) for e in "AB"])
        out = safety.with_failure(state, "B", 3)
        self.assertEqual(list(out.t_trip_s[~out.up]), [3, 4])
        self.assertEqual(set(out.edge_id[~out.up]), {"B"})
        self.assertTrue(state.up.all())                               # the input is not changed


if __name__ == "__main__":
    unittest.main()
