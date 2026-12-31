"""Unit tests for src/mediedge/choosers.py (Phase 4 task 5, #106), on small made-up trips.

    python -m unittest discover tests
"""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mediedge import choosers as ch  # noqa: E402
from mediedge.runner import Rules, Seen, play, totals  # noqa: E402
from test_runner import at, servers, trip  # noqa: E402

NEAR = {"A": ["B", "C"], "B": ["A", "C", "D"], "C": ["A", "B"], "D": ["B"]}
AREAS = {(a, b): 0 if a == b else 1 if b in NEAR[a] else 2 for a in NEAR for b in NEAR}


def seen(**kw):
    d = dict(t=0, cur_edge="A", ai_edge="A", prep_edge=None, next_edge="B", next_in_s=30.0, prob=1.0, stay_s=np.nan,
             stay_open=False, after_edge=None, load={"A": 0.5, "B": 0.5, "C": 0.5, "D": 0.5}, free={}, signal={})
    return Seen(**{**d, **kw})


class Rules_(unittest.TestCase):
    def test_never_move(self):
        log = play(trip(("A", 30), ("B", 20)), ch.never_move, Rules(20))
        self.assertEqual((totals(log)["preparations"], set(log.ai_edge)), (0, {"A"}))

    def test_skip_short_limit(self):
        self.assertEqual([ch.SkipShort(p, 10, 15).min_stay_s for p in (5, 10, 20, 30)], [20, 25, 35, 45])

    def test_skip_short_next_area(self):
        skip = ch.SkipShort(20, 10, 15)
        self.assertEqual(skip(seen(stay_s=34)), "A")
        self.assertEqual(skip(seen(stay_s=35)), "B")
        self.assertEqual(skip(seen(stay_s=10, stay_open=True)), "B")      # at least 10 s: not known to be short
        self.assertEqual(skip(seen()), "B")                               # no forecast
        self.assertEqual(skip(seen(stay_s=34, prep_edge="B")), "B")       # started: go on
        self.assertIsNone(skip(seen(stay_s=100, next_in_s=90)))           # too far ahead

    def test_skip_short_passes_an_area(self):
        # A -> B (20 s) -> C: the AI goes from A straight to C
        t = trip(("A", 40), ("B", 20), ("C", 40))
        t["stay_s"] = [20.0] * 40 + [40.0] * 20 + [np.nan] * 40
        log = play(t, ch.SkipShort(10, 10, 15), Rules(10))
        self.assertEqual((list(log.ai_edge.unique()), at(log, "start"), at(log, "switch")), (["A", "C"], [40], [60]))

    def test_skip_short_finishes_a_late_move(self):
        # missed move into B with 30 s left there: enough when it starts, and not given up later
        t = trip(("A", 20), ("B", 30), ("A", 30), nxt={i: None for i in range(20)})
        log = play(t, ch.SkipShort(10, 10, 15), Rules(10))
        self.assertEqual((at(log, "start")[0], at(log, "switch")[0]), (20, 30))


class B5(unittest.TestCase):
    def test_signal_against_load(self):
        s = seen(signal={"A": 10, "B": 20, "C": 15}, load={"A": 0.5, "B": 0.9, "C": 0.1})
        self.assertEqual(ch.SignalLoad(0, -6)(s), "B")                    # only signal
        self.assertEqual(ch.SignalLoad(20, -6)(s), "C")                   # B 18, C 5 + 2 = 7, A 10 + 10 = 20

    def test_weak_and_full_servers_are_left_out(self):
        s = seen(signal={"A": 0, "B": 20, "C": -7}, load={"A": 0.99, "B": 0.99, "C": 0}, free={"A": False, "B": False})
        self.assertEqual(ch.SignalLoad(80, -6)(s), "A")                   # C too weak, B full; A is its own server
        self.assertEqual(ch.SignalLoad(80, -6)(seen()), "A")              # no signal known

    def test_signal_of_a_server_is_its_strongest_tower(self):
        x = pd.DataFrame({"P-1": [1.0, np.nan], "P-2": [3.0, 0.0], "Q-1": [5.0, 6.0], "R-1": [2.0, 9.0]})
        d = ch.server_signals(x, {"P-1": "P", "P-2": "P", "Q-1": "Q", "R-1": "R"}, {"P": "A", "Q": "A", "R": "B"})
        self.assertEqual((list(d.A), list(d.B)), ([5, 6], [2, 9]))
        self.assertEqual(list(ch.server_signals(x[["P-1"]], {"P-1": "P"}, {"P": "A"}).A), [1, 1])


class Options(unittest.TestCase):
    def test_three_choices(self):
        s = seen(load={"A": 0.5, "B": 0.5, "C": 0.8, "D": 0.1})
        self.assertEqual(ch.options(s, "B", NEAR), {"stay": "A", "next": "B", "neighbour": "D"})
        s = s._replace(free={"B": False, "D": False})
        self.assertEqual(ch.options(s, "B", NEAR), {"stay": "A", "neighbour": "C"})

    def test_back_to_the_ai_server(self):
        s = seen(cur_edge="B", next_edge="A", load={"B": 0.1, "C": 0.2})
        self.assertEqual(ch.options(s, "A", NEAR), {"stay": "A", "neighbour": "B"})


class Once(unittest.TestCase):
    def count(self, t, answer, state=None, prep=10):
        asked = []

        def decide(s, move):
            asked.append((s.t, move))
            return answer(s, move)
        return asked, play(t, ch.DecideOnce(decide), Rules(prep), state)

    def test_one_decision_per_move(self):
        asked, log = self.count(trip(("A", 30), ("B", 30), ("C", 30)), lambda s, m: m)
        self.assertEqual((asked, at(log, "switch")), ([(0, "B"), (31, "C")], [30, 60]))

    def test_a_late_move_is_finished_first(self):
        asked, log = self.count(trip(("A", 10), ("B", 60), ("C", 30)), lambda s, m: m, prep=25)
        self.assertEqual((asked, at(log, "switch")), ([(0, "B"), (26, "C")], [25, 70]))

    def test_a_missed_move_gets_a_decision(self):
        asked, log = self.count(trip(("A", 30), ("B", 30), nxt={t: None for t in range(30)}), lambda s, m: m)
        self.assertEqual((asked, at(log, "switch")), ([(30, "B")], [40]))

    def test_a_neighbour_for_a_missed_move_is_used_as_soon_as_it_is_ready(self):
        t = trip(("A", 30), ("B", 60), ("C", 30), nxt={t: None for t in range(30)})
        asked, log = self.count(t, lambda s, m: "D" if m == "B" else m)
        self.assertEqual((asked, at(log, "start"), at(log, "switch")), ([(30, "B"), (41, "C")], [30, 41], [40, 90]))
        self.assertEqual(set(log.needed_in_s[30:41]), {0})                # late: the Phase 5 trigger must not wait
        self.assertEqual(at(log, "cancel"), [])

    def test_a_missed_move_with_a_neighbour_counts_when_the_ai_stops(self):
        t = trip(("A", 30), ("B", 60), nxt={t: None for t in range(30)})
        log = play(t, ch.DecideOnce(lambda s, m: "D"), Rules(10, case="stops"))
        self.assertEqual(list(log.t_trip_s[~log.running]), list(range(30, 40)))

    def test_a_late_neighbour_does_not_wait_for_an_old_preparation(self):
        # C is being prepared, the ambulance enters B, D is chosen: C is cancelled at once, not after 5 s
        t = trip(("A", 30), ("B", 60), nxt={t: "C" for t in range(30)})
        asked, log = self.count(t, lambda s, m: "D" if m == "B" else m, prep=40)
        self.assertEqual((at(log, "cancel"), at(log, "start"), at(log, "switch")), ([30], [0, 31], [71]))

    def test_a_neighbour_for_a_predicted_move_still_waits(self):
        asked, log = self.count(trip(("A", 30), ("B", 30)), lambda s, m: "C")
        self.assertEqual((at(log, "start"), at(log, "switch")), ([0], [30]))

    def test_a_stay_on_a_full_server_is_asked_once(self):
        full = {("A", t) for t in range(5, 60)}
        asked, log = self.count(trip(("A", 40), ("B", 20)), lambda s, m: s.ai_edge, servers(60, full=full))
        self.assertEqual((asked, totals(log)["preparations"]), ([(0, "B")], 0))

    def test_stay_is_kept_and_the_next_move_is_asked(self):
        asked, log = self.count(trip(("A", 30), ("B", 30), ("C", 30)), lambda s, m: s.ai_edge if m == "B" else m)
        self.assertEqual((asked, list(log.ai_edge.unique())), ([(0, "B"), (30, "C")], ["A", "C"]))

    def test_a_neighbour_is_reached_without_a_prediction_at_the_end(self):
        t = trip(("A", 30), ("B", 30), nxt={t: None for t in range(25, 30)})
        asked, log = self.count(t, lambda s, m: "C")
        self.assertEqual((asked, at(log, "switch"), set(log.ai_edge[30:])), ([(0, "B")], [30], {"C"}))

    def test_a_short_other_prediction_does_not_change_the_first_answer(self):
        t = trip(("A", 40), ("B", 20), nxt={10: "C", 11: "C"})
        asked, log = self.count(t, lambda s, m: m)
        self.assertEqual((asked, at(log, "cancel")), ([(0, "B"), (10, "C")], []))

    def test_full_before_the_start_asks_again(self):
        full = {("B", t) for t in range(3)}
        asked, log = self.count(trip(("A", 40), ("B", 20)), lambda s, m: "B" if s.t < 2 else "C", servers(60, full=full))
        self.assertEqual((asked, at(log, "start")), ([(0, "B"), (1, "B"), (2, "B")], [2]))
        full = {("B", t) for t in range(5, 8)}                            # after the start: the runner's rule
        asked, log = self.count(trip(("A", 40), ("B", 20)), lambda s, m: m, servers(60, full=full))
        self.assertEqual((asked, at(log, "cancel")), ([(0, "B")], []))


class B6(unittest.TestCase):
    def best(self, *w, **kw):
        return ch.FixedMix(*w, NEAR, AREAS)(seen(**kw))

    def test_each_weight(self):
        load = {"A": 0.5, "B": 0.4, "C": 0.8, "D": 0.35}
        self.assertEqual(self.best(0, 0, 0, load=load), "D")              # the lowest load
        self.assertEqual(self.best(0, 0.1, 0, load=load), "B")            # D is one area from B
        self.assertEqual(self.best(0.2, 0, 0, load=load), "A")            # moving costs more than it gains
        self.assertEqual(self.best(0, 0, 0.01, load=load, signal={"A": 0, "B": 20, "C": 0, "D": 5}), "B")

    def test_response_time_instead_of_the_load(self):
        # A 0.5, B 0.6: 60 + 10 ms (one area away) and 75 ms, close together; B 0.95 is over the cap of 500 ms
        def b6(move, **load):
            m = ch.FixedMix(move, 0, 0, NEAR, AREAS, response=(30, 10, 500))
            return m(seen(load={"A": 0.5, "B": 0.6, "C": 0.98, "D": 0.98, **load}))
        self.assertEqual((b6(0), b6(0, A=0.55), b6(0.05, A=0.55)), ("A", "B", "A"))
        self.assertEqual(b6(0, A=0.99, B=0.95), "A")                      # both at the cap: a tie is a stay

    def test_a_tie_is_a_stay(self):
        self.assertEqual(self.best(0, 0, 0), "A")

    def test_project_config_loads(self):
        self.assertEqual(ch.load_config()["margin_s"], 10)


if __name__ == "__main__":
    unittest.main()
