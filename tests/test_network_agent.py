"""Tests for src/mediedge/network_agent.py (Phase 6 task 2): messages, the rules and the safety check of the answers."""
import json
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mediedge import network_agent as na  # noqa: E402


def row(road=None, hmm=None, prob=0.9, right=None, since=None):
    """One trip second. road / hmm: (next edge, in s, stay s) or None."""
    r = {"trip_id": "x", "t_trip_s": 10, "cur_site": "M01", "cur_edge": "E-01", "sinr_db": 12.34,
         "road_graph_right_last_move": right, "seconds_since_last_move": since, "pred_edge_prob": prob, "tier": "PREPARE"}
    for tool, v in (("road", road), ("hmm", hmm)):
        e, t, s = v if v else (np.nan, np.nan, np.nan)
        r.update({f"pred_next_edge_{tool}": e, f"pred_next_edge_in_s_{tool}": t, f"stay_s_{tool}": s,
                  f"stay_open_{tool}": False})
    return r


def answer(msg, **change):
    a = na.reference(msg)
    a.update({"reason": "test", **change})
    return json.dumps(a)


class Message(unittest.TestCase):
    def test_both_tools(self):
        m = na.message(row(("E-02", 41.14, 59.8), ("E-02", 41.14, 59.8), prob=0.976, right=True, since=23.0))
        self.assertEqual(m["road_graph"], {"next_edge": "E-02", "in_s": 41.1, "stay_s": 59.8, "stay_open": False})
        self.assertEqual((m["hmm"]["edge_prob"], m["hmm"]["tier"]), (0.98, "PREPARE"))
        self.assertEqual(m["flags"], {"tools_agree": True, "road_graph_right_last_move": True, "seconds_since_last_move": 23})
        self.assertEqual(m["now"]["sinr_db"], 12.3)
        self.assertNotIn("trip_id", na.model_view(m))

    def test_no_prediction_and_a_weak_hmm(self):
        m = na.message(row(None, ("E-03", 20, 30), prob=0.15))
        self.assertEqual((m["road_graph"], m["hmm"]), (None, None))         # below 0.2 the HMM only monitors
        self.assertEqual(na.message(row(None, ("E-03", 20, 30), prob=0.3))["hmm"]["tier"], "STANDBY")
        self.assertIsNone(na.message(row(right=np.nan))["flags"]["road_graph_right_last_move"])


class Flags(unittest.TestCase):
    def test_seconds_since_the_move_and_whether_the_road_graph_named_it(self):
        t = pd.DataFrame({"t_trip_s": range(6), "cur_edge": ["A", "A", "A", "B", "B", "C"],
                          "pred_next_edge_road": ["B", "B", np.nan, "D", "D", np.nan]})
        f = na.trip_flags(t)
        self.assertEqual(list(f.seconds_since_last_move.fillna(-1)), [-1, -1, -1, 0, 1, 0])
        self.assertEqual(list(f.road_graph_right_last_move), [None, None, None, True, True, False])


class Rules(unittest.TestCase):
    def test_agree_disagree_one_tool_none(self):
        both = na.message(row(("E-02", 40, 60), ("E-02", 41, 61), prob=0.9))
        self.assertEqual((na.reference(both)["source"], na.reference(both)["in_s"], na.reference(both)["prob"]),
                         ("both", 40, 0.9))
        split = row(("E-02", 40, 60), ("E-03", 35, 50), prob=0.8)
        self.assertEqual(na.reference(na.message(split))["next_edge"], "E-02")                   # road graph was right
        off = na.reference(na.message({**split, "road_graph_right_last_move": False}))
        self.assertEqual((off["next_edge"], off["alert"], off["prob"]), ("E-03", "off_route", 0.8))
        self.assertEqual(na.reference(na.message(row(("E-02", 40, 60))))["prob"], 1.0)
        self.assertEqual(na.reference(na.message(row()))["source"], "none")

    def test_a_weak_hmm_names_no_server(self):
        a = na.reference(na.message(row(None, ("E-03", 20, 30), prob=0.4)))
        self.assertEqual((a["next_edge"], a["prob"], a["alert"]), (None, 0.4, "low_confidence"))


class Check(unittest.TestCase):
    def setUp(self):
        self.m = na.message(row(("E-02", 40, 60), ("E-03", 35, 50), prob=0.8))

    def test_the_rules_answer_passes(self):
        ans, problems = na.check(answer(self.m), self.m)
        self.assertEqual((ans["next_edge"], problems), ("E-02", []))
        self.assertIsNotNone(na.check("Sure! " + answer(self.m) + " Hope it helps.", self.m)[0])   # text around it

    def test_following_the_other_tool_is_allowed_if_copied(self):
        text = answer(self.m, next_edge="E-03", in_s=35, stay_s=50, prob=0.8, source="hmm")
        self.assertEqual(na.check(text, self.m)[1], [])

    def test_rejected(self):
        cases = {"not json at all": ["not_json"],
                 json.dumps({"next_edge": "E-02"}): ["missing:in_s"],
                 answer(self.m, next_edge="E-09"): ["unknown_edge"],
                 answer(self.m, in_s=38.0): ["changed:in_s"],
                 answer(self.m, prob=0.95): ["changed:prob"],
                 answer(self.m, next_edge="E-03"): ["changed:next_edge"],   # E-03, but "source" is the road graph
                 answer(self.m, source="maybe"): ["bad:source"],
                 answer(self.m, reason="word " * 21): ["bad:reason"]}
        for text, expected in cases.items():
            ans, problems = na.check(text, self.m)
            self.assertIsNone(ans, text)
            self.assertEqual(problems[:len(expected)], expected, text)

    def test_no_prediction(self):
        m = na.message(row())
        self.assertEqual(na.check(answer(m), m)[1], [])
        self.assertEqual(na.check(answer(m, in_s=30), m)[1], ["changed:none"])


class Rounding(unittest.TestCase):
    def test_copied_numbers_may_differ_by_the_rounding_only(self):
        m = na.message(row(("E-02", 40.04, 60), None))
        self.assertEqual(na.check(answer(m, in_s=40.0), m)[1], [])
        self.assertEqual(na.check(answer(m, in_s=40.2), m)[1], ["changed:in_s"])


if __name__ == "__main__":
    unittest.main()
