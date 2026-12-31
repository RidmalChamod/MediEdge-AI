"""Unit tests for src/mediedge/linucb.py (Phase 4 task 6, #107), on small made-up examples.

    python -m unittest discover tests
"""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mediedge import linucb as lu  # noqa: E402
from mediedge.runner import Rules, play  # noqa: E402
from test_choosers import AREAS, NEAR, seen  # noqa: E402
from test_runner import servers, trip  # noqa: E402

C = lu.Context(NEAR, AREAS, ai_ms=30, rtt_per_area_ms=10, response_cap_ms=500, time_cap_s=120)
COST = {"interruption_s": 10, "over_limit_s": 3, "wasted": 1, "moves": 0.5}
N = len(lu.INPUTS)


def named(s, move, server, signal=5.0):
    return dict(zip(lu.INPUTS, lu.inputs(s, move, server, signal, C)))


def row(**kw):
    return np.array([kw.get(n, 0.0) for n in lu.INPUTS], dtype=float)


def plain():
    return lu.Scaler(np.zeros(N), np.ones(N), 0.0, 1.0)


class Inputs(unittest.TestCase):
    def test_a_predicted_move(self):
        d = named(seen(stay_s=40.0, load={"A": 0.5, "B": 0.98}, prob=0.8), "B", "A")
        self.assertEqual(d, {"response_ms": 70, "needed_in_s": 30, "needed_missing": 0, "stay_s": 40, "stay_missing": 0,
                             "prob": 0.8, "signal_db": 5})               # 30 / 0.5 + one area to B
        self.assertEqual(named(seen(load={"B": 0.98}), "B", "B")["response_ms"], 500)     # 1,500 ms: the cap

    def test_missing_and_open_stays(self):
        for kw in ({"stay_s": np.nan}, {"stay_s": 20.0, "stay_open": True}):
            d = named(seen(**kw), "B", "B")
            self.assertEqual((d["stay_s"], d["stay_missing"]), (120, 1))
        self.assertEqual(named(seen(stay_s=300.0), "B", "B")["stay_s"], 120)

    def test_a_missed_move(self):
        d = named(seen(cur_edge="B", next_edge="C", next_in_s=25.0, stay_s=99.0), "B", "B")
        self.assertEqual((d["needed_in_s"], d["needed_missing"], d["stay_s"], d["stay_missing"]), (0, 0, 25, 0))
        d = named(seen(cur_edge="B", next_edge=None, next_in_s=np.inf), "B", "B")
        self.assertEqual((d["stay_s"], d["stay_missing"]), (120, 1))

    def test_signal_is_the_average_of_the_last_seconds_of_the_serving_cell(self):
        sinr = pd.DataFrame({"P": [np.nan, 2.0, 4.0, 6.0], "Q": [9.0, 9.0, 9.0, 0.0]})
        x = lu.serving_signal(sinr, pd.Series(["P", "P", "P", "Q"]), 2)
        self.assertTrue(np.isnan(x[0]))
        self.assertEqual(list(x[1:]), [2, 3, 2])                          # never a later second


class Scaling(unittest.TestCase):
    def test_mean_0_spread_1_and_constant_inputs_left_out(self):
        x = np.array([row(response_ms=r, prob=1.0, signal_db=r) for r in (50, 100, 150)])
        s = lu.Scaler.fit(x, np.array([0.0, 10.0]), leave_out=("signal_db",))
        z = np.array([s.x(v) for v in x])
        self.assertTrue((z[:, 0] == 1).all())                             # the constant input
        i = 1 + lu.INPUTS.index("response_ms")
        self.assertAlmostEqual(z[:, i].mean(), 0)
        self.assertAlmostEqual(z[:, i].std(), 1)
        self.assertTrue((np.delete(z, [0, i], axis=1) == 0).all())        # prob never changes, signal left out
        self.assertEqual((s.cost(5.0), s.cost(10.0)), (0, 1))

    def test_a_missing_value_is_the_average(self):
        s = lu.Scaler.fit(np.array([row(signal_db=v) for v in (0.0, 10.0, np.nan)]), np.array([0.0, 1.0]))
        self.assertEqual(s.x(row(signal_db=np.nan))[1 + lu.INPUTS.index("signal_db")], 0)


class Learning(unittest.TestCase):
    def test_same_as_ridge_regression(self):
        rng, m = np.random.default_rng(1), lu.Model(plain(), ridge=2.0)
        x, y = rng.normal(size=(40, N)), rng.normal(size=40)
        for a, b in zip(x, y):
            m.learn("next", a, b)
        full = np.c_[np.ones(40), x]
        np.testing.assert_allclose(m.weights["next"], np.linalg.solve(2 * np.eye(N + 1) + full.T @ full, full.T @ y))
        self.assertEqual((m.seen, m.weights["stay"].any()), ({"stay": 0, "next": 40, "neighbour": 0}, False))

    def test_finds_the_best_choice(self):
        # real cost: stay 1 always; next = its response time (scaled). So next is best below 1, stay above it
        rng, m = np.random.default_rng(2), lu.Model(plain(), ridge=1.0)
        for _ in range(500):
            o = {"stay": row(), "next": row(response_ms=rng.uniform(-3, 5))}
            k = m.choose(o, explore=0.5)
            m.learn(k, o[k], (1.0 if k == "stay" else o[k][0]) + rng.normal(0, 0.1))
        got = [m.choose({"stay": row(), "next": row(response_ms=r)}, 0) for r in (-1, 0.5, 1.5, 3)]
        self.assertEqual(got, ["next", "next", "stay", "stay"])

    def test_exploring_tries_what_it_does_not_know(self):
        m = lu.Model(plain(), ridge=1.0)
        for _ in range(20):
            m.learn("stay", row(), -0.1)
        o = {"stay": row(), "next": row()}
        self.assertEqual((m.choose(o, 0), m.choose(o, 1)), ("stay", "next"))

    def test_only_offered_choices(self):
        m = lu.Model(plain(), ridge=1.0)
        m.learn("neighbour", row(), -100)
        self.assertEqual(m.choose({"stay": row(), "next": row()}, 0), "stay")          # a tie


class InTheRunner(unittest.TestCase):
    def run_trip(self, t, pick, state=None, rules=Rules(10, switch_s=1)):
        c = lu.LinUCB(pick, C, pd.Series(dtype=float))
        return c, play(t, c, rules, state)

    def costs(self, c, log, over=()):
        return list(lu.decision_costs(log, c.decisions, log.t_trip_s.isin(over).to_numpy(), COST))

    def test_judged_while_the_ambulance_is_in_the_area(self):
        # B from 30 to 59: seconds 20-29 are not counted for the move to B, 40-44 are, 60 belongs to the move to C
        t = trip(("A", 30), ("B", 30), ("C", 30))
        c, log = self.run_trip(t, lambda o: "next")
        self.assertEqual([(d.t, d.move, d.choice) for d in c.decisions], [(0, "B", "next"), (31, "C", "next")])
        over = [*range(20, 30), *range(40, 45), 60]
        self.assertEqual(self.costs(c, log, over), [10.5 + 5 * 3, 10.5 + 3])
        c, log = self.run_trip(t, lambda o: "stay")                       # the same seconds, without the moves
        self.assertEqual((len(c.decisions), self.costs(c, log, over)), (2, [5 * 3, 3]))

    def test_a_missed_move_counts_from_the_decision(self):
        c, log = self.run_trip(trip(("A", 30), ("B", 30), nxt={t: None for t in range(30)}), lambda o: "next")
        self.assertEqual([(d.t, d.move) for d in c.decisions], [(30, "B")])
        self.assertEqual(self.costs(c, log, range(25, 35)), [10.5 + 5 * 3])

    def test_a_wrong_prediction_costs_only_the_wasted_preparation(self):
        # C is predicted until 20, then B, where the ambulance goes
        c, log = self.run_trip(trip(("A", 40), ("B", 30), nxt={t: "C" for t in range(20)}), lambda o: "next")
        self.assertEqual([d.move for d in c.decisions], ["C", "B"])
        self.assertEqual(self.costs(c, log, [45]), [1, 10.5 + 3])

    def test_project_config_loads(self):
        self.assertEqual(lu.load_config()["explore"], [0.1, 0.5, 1, 2])


if __name__ == "__main__":
    unittest.main()
