"""Unit tests for src/mediedge/runner.py (Phase 4 task 3, #95), on small made-up trips.

    python -m unittest discover tests
"""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mediedge import runner  # noqa: E402
from mediedge.runner import Rules, always_move, play, totals  # noqa: E402


def trip(*parts, nxt=None):
    """('A', 30), ('B', 20) -> the ambulance is 30 s in A, then 20 s in B; the prediction is right every second.
    nxt: {second: server or None} replaces the prediction (a server is then predicted in 10 s)."""
    cur = [e for e, n in parts for _ in range(n)]
    rows, start = [], 0
    for k, (e, n) in enumerate(parts):
        for i in range(n):
            last = k + 1 == len(parts)
            rows.append([start + i, None if last else parts[k + 1][0], np.inf if last else n - i])
        start += n
    d = pd.DataFrame(rows, columns=["t_trip_s", "next_edge", "next_in_s"]).astype({"next_in_s": float})
    d["next_edge"] = d.next_edge.astype(object)
    for t, e in (nxt or {}).items():
        d.at[t, "next_edge"], d.at[t, "next_in_s"] = e, np.inf if e is None else 10.0
    return d.assign(trip_id="x", cur_edge=cur, prob=1.0, stay_s=np.nan, stay_open=False, after_edge=None)


def servers(seconds, full=(), down=()):
    """Loads 0.5; full / down: {(server, second), ...}."""
    return pd.DataFrame([{"t_trip_s": t, "edge_id": e, "load": 0.99 if (e, t) in full else 0.5, "up": (e, t) not in down}
                         for t in range(seconds) for e in "ABC"])


def at(log, command):
    return list(log.t_trip_s[log.command == command])


class Move(unittest.TestCase):
    def test_ready_in_time_switches_when_the_ambulance_enters(self):
        for case in runner.CASES:
            log = play(trip(("A", 30), ("B", 20)), always_move, Rules(prep_s=20, case=case))
            self.assertEqual((at(log, "start"), at(log, "switch")), ([0], [30]))
            self.assertEqual(list(log.ai_edge), ["A"] * 30 + ["B"] * 20)
            self.assertEqual(totals(log)["interruption_s"], 0)

    def test_late_server(self):
        # 10 s warning, 25 s preparation: 15 s late, as max(0, preparation - lead) of 0017
        log = play(trip(("A", 10), ("B", 40)), always_move, Rules(prep_s=25, case="stops"))
        self.assertEqual((at(log, "switch"), totals(log)["interruption_s"]), ([25], 15))
        log = play(trip(("A", 10), ("B", 40)), always_move, Rules(prep_s=25, case="runs"))
        self.assertEqual((at(log, "switch"), totals(log)["interruption_s"]), ([25], 0))
        self.assertEqual(totals(log)["ai_elsewhere_s"], 15)           # on A while the ambulance is in B

    def test_a_missed_move_starts_on_arrival(self):
        log = play(trip(("A", 30), ("B", 30), nxt={t: None for t in range(30)}), always_move, Rules(10, case="stops"))
        self.assertEqual((at(log, "start"), totals(log)["interruption_s"]), ([30], 10))

    def test_switch_time_counts_for_every_move(self):
        for case in runner.CASES:
            log = play(trip(("A", 30), ("B", 20)), always_move, Rules(20, switch_s=2, case=case))
            self.assertEqual(list(log.t_trip_s[~log.running]), [30, 31])

    def test_early_switch(self):
        go = lambda s: "B"                                            # noqa: E731
        log = play(trip(("A", 30), ("B", 20)), go, Rules(20, early_switch=True))
        self.assertEqual(at(log, "switch"), [20])

    def test_staying(self):
        log = play(trip(("A", 30), ("B", 20)), lambda s: None, Rules(20, case="stops"))
        self.assertEqual(totals(log), {"interruption_s": 0, "preparations": 0, "wasted": 0, "moves": 0,
                                       "ai_elsewhere_s": 20})

    def test_a_neighbour_the_ambulance_never_enters(self):
        # the choice is C while the ambulance goes from A to B: the AI switches when the ambulance leaves A
        log = play(trip(("A", 30), ("B", 20)), lambda s: "C", Rules(10))
        self.assertEqual((at(log, "switch"), set(log.ai_edge[30:])), ([30], {"C"}))


class NeededIn(unittest.TestCase):
    def test_next_server_and_missed_move(self):
        log = play(trip(("A", 30), ("B", 30), nxt={t: None for t in range(10, 30)}), always_move, Rules(40))
        self.assertEqual((log.needed_in_s[0], log.needed_in_s[9]), (30, 21))
        self.assertTrue(log.needed_in_s[10:30].isna().all())          # nothing chosen
        self.assertEqual(set(log.needed_in_s[30:40]), {0})            # already in B, the AI is still on A

    def test_a_neighbour_is_needed_when_the_ambulance_leaves(self):
        log = play(trip(("A", 30), ("B", 20), nxt={5: None}), lambda s: "C", Rules(10))
        self.assertEqual((log.needed_in_s[0], log.needed_in_s[29]), (30, 1))
        self.assertTrue(np.isnan(log.needed_in_s[5]))                 # no predicted time


class Cancel(unittest.TestCase):
    def test_another_choice_cancels_after_5_seconds(self):
        log = play(trip(("A", 60), ("B", 20), nxt={t: "C" for t in range(10)}), always_move, Rules(20))
        self.assertEqual((at(log, "start"), at(log, "cancel")), ([0, 15], [14]))   # B from second 10: 5 s, then start
        self.assertEqual((totals(log)["wasted"], totals(log)["moves"]), (1, 1))

    def test_a_short_change_is_ignored(self):
        log = play(trip(("A", 60), ("B", 20), nxt={t: "C" for t in range(10, 14)}), always_move, Rules(20))
        self.assertEqual((at(log, "start"), at(log, "cancel")), ([0], []))

    def test_cancels_at_once_when_the_ambulance_is_already_in_another_area(self):
        # C is predicted all the time, but the ambulance enters B
        log = play(trip(("A", 30), ("B", 40), nxt={t: "C" for t in range(30)}), always_move, Rules(10))
        self.assertEqual((at(log, "cancel"), at(log, "start"), at(log, "switch")), ([30], [0, 31], [41]))
        self.assertEqual(log.reason[30], "already_elsewhere")

    def test_no_prediction_keeps_the_preparation(self):
        # the prediction is gone for the last 8 s before the ambulance arrives
        log = play(trip(("A", 40), ("B", 20), nxt={t: None for t in range(32, 40)}), always_move, Rules(20, case="stops"))
        self.assertEqual((at(log, "cancel"), at(log, "switch"), totals(log)["interruption_s"]), ([], [40], 0))

    def test_no_prediction_for_60_seconds_cancels(self):
        log = play(trip(("A", 100), nxt={0: "B"}), always_move, Rules(20))
        self.assertEqual(at(log, "cancel"), [61])
        self.assertEqual(log.reason[61], "not_predicted")

    def test_naming_its_own_server_is_a_decision_to_stay(self):
        t = trip(("A", 40), ("B", 20), nxt={t: None for t in range(10, 40)})         # no prediction from second 10
        self.assertEqual(at(play(t, lambda s: "B" if s.t < 10 else "A", Rules(20)), "cancel"), [14])
        self.assertEqual(at(play(t, lambda s: "B" if s.t < 10 else None, Rules(20)), "cancel"), [])

    def test_a_decision_to_stay_cancels(self):
        choose = lambda s: "B" if s.t < 10 else None                  # noqa: E731  B is still predicted: it is a decision
        self.assertEqual(at(play(trip(("A", 40), ("B", 20)), choose, Rules(20)), "cancel"), [14])


class Servers(unittest.TestCase):
    T = trip(("A", 40), ("B", 20))

    def test_a_full_server_is_not_started(self):
        log = play(self.T, always_move, Rules(20), servers(60, full={("B", t) for t in range(3)}))
        self.assertEqual((at(log, "start"), list(log.reason[:3])), ([3], ["target_full"] * 3))

    def test_full_cancels_only_after_5_seconds(self):
        log = play(self.T, always_move, Rules(20), servers(60, full={("B", t) for t in range(10, 14)}))
        self.assertEqual(at(log, "cancel"), [])
        log = play(self.T, always_move, Rules(20), servers(60, full={("B", t) for t in range(10, 20)}))
        self.assertEqual((at(log, "cancel"), at(log, "start")), ([14], [0, 20]))

    def test_down_cancels_at_once(self):
        log = play(self.T, always_move, Rules(20), servers(60, down={("B", t) for t in range(10, 60)}))
        self.assertEqual((at(log, "cancel"), log.reason[10], set(log.ai_edge)), ([10], "target_down", {"A"}))

    def test_stops_while_the_server_of_the_area_is_full_or_down(self):
        for bad in ({"full": {("B", t) for t in range(60)}}, {"down": {("B", t) for t in range(60)}}):
            log = play(self.T, always_move, Rules(20, case="stops"), servers(60, **bad))
            self.assertEqual((totals(log)["interruption_s"], at(log, "start")), (20, []))
            log = play(self.T, always_move, Rules(20, case="runs"), servers(60, **bad))
            self.assertEqual(totals(log)["interruption_s"], 0)

    def test_the_load_is_that_of_the_server_the_ai_runs_on(self):
        s = servers(60)
        s.loc[s.edge_id == "B", "load"] = 0.2
        log = play(self.T, always_move, Rules(20), s)
        self.assertEqual((log.load[39], log.load[40]), (0.5, 0.2))

    def test_choosers_see_only_the_present(self):
        seen = []
        play(self.T, lambda s: seen.append(s), Rules(20), servers(60))
        self.assertEqual(seen[0]._fields, ("t", "cur_edge", "ai_edge", "prep_edge", "next_edge", "next_in_s", "prob",
                                           "stay_s", "stay_open", "after_edge", "load", "free", "signal"))


class Input(unittest.TestCase):
    TRUTH = pd.DataFrame({"trip_id": "x", "traffic": "peak", "seed": 1, "t_trip_s": range(4), "cur_site": list("PPPQ"),
                          "next_site": ["Q"] * 3 + [None], "next_in_s": [3, 2, 1, np.nan], "cur_edge": list("AAAB"),
                          "next_edge": ["B"] * 3 + [None], "next_edge_in_s": [3, 2, 1, np.nan]})

    def test_site_predictions_and_edge_predictions(self):
        site = pd.DataFrame({"trip_id": "x", "t_trip_s": [0, 1], "pred_site": ["Q", "P"], "pred_in_s": [3.0, 9.0]})
        d = runner.trip_rows(site, self.TRUTH, {"P": "A", "Q": "B"})
        self.assertEqual((d.next_edge[0], d.next_in_s[0], d.prob[0]), ("B", 3.0, 1.0))
        self.assertTrue(d.next_edge[1] is None and np.isinf(d.next_in_s[1]))      # same server, or no row: nothing
        edge = site.assign(prob=0.5, pred_next_edge=["C", None], pred_next_edge_in_s=[7.0, np.nan],
                           pred_edge_prob=[0.7, 0.1], stay_s=[20.0, np.nan], after_edge=["B", None])
        d = runner.trip_rows(edge, self.TRUTH, {"P": "A", "Q": "B"})
        self.assertEqual((d.next_edge[0], d.next_in_s[0], d.prob[0], d.stay_s[0], d.after_edge[0]), ("C", 7.0, 0.7, 20.0, "B"))
        self.assertEqual(list(d.prob[2:]), [0.0, 0.0])                            # no prediction row: not sure at all

    def test_bad_rules_stop(self):
        for bad in ({"prep_s": 0}, {"prep_s": 5, "case": "x"}, {"prep_s": 5, "switch_s": -1}):
            with self.assertRaises(ValueError):
                Rules(**bad)

    def test_project_config_loads(self):
        self.assertFalse(runner.load_config()["early_switch"])


if __name__ == "__main__":
    unittest.main()
