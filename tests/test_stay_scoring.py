"""Unit tests for src/mediedge/stay_scoring.py (Phase 4 task 4, #105), on small made-up trips played by the runner.

    python -m unittest discover tests
"""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mediedge import edge_servers as es  # noqa: E402
from mediedge import stay_scoring as ss  # noqa: E402
from mediedge.runner import Rules, always_move, play  # noqa: E402

AREAS = {(a, b): (0 if a == b else 2 if {a, b} == {"A", "C"} else 1) for a in "ABC" for b in "ABC"}   # A - B - C


def trip(*parts, nxt=None):
    """('A', 30), ('B', 20) -> 30 s in A, then 20 s in B; the prediction is right every second.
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
    return d.assign(trip_id="x", cur_edge=cur, prob=1.0, stay_s=np.nan, after_edge=None)


def servers(seconds, load=0.5, full=(), down=()):
    """Every server at `load`; full / down: {(server, second), ...}."""
    return pd.DataFrame([{"t_trip_s": t, "edge_id": e, "load": 0.99 if (e, t) in full else load,
                          "up": (e, t) not in down} for t in range(seconds) for e in "ABC"])


def table(log, switch_s=0, ai=(30,), rtt=(10,), limit=100):
    return ss.score(log, AREAS, switch_s, list(ai), list(rtt), limit)


class Measures(unittest.TestCase):
    def test_a_good_move(self):
        log = play(trip(("A", 30), ("B", 20)), always_move, Rules(20, case="stops"), servers(50))
        r = table(log).iloc[0]
        self.assertEqual((r.interruption_s, r.wasted, r.preparations, r.moves, r.over_limit_s), (0, 0, 1, 1, 0))

    def test_staying_is_not_a_missed_move(self):
        # the AI stays on A: no interruption, no move, no waste; its distance shows up as extra delay
        log = play(trip(("A", 30), ("B", 20)), lambda s: None, Rules(20, case="stops"), servers(50, load=0.7))
        r = table(log, ai=(30,), rtt=(10,)).iloc[0]
        self.assertEqual((r.interruption_s, r.moves, r.wasted), (0, 0, 0))
        self.assertEqual(r.over_limit_s, 20)            # in B: 30 / 0.3 + 1 area x 10 = 110 ms > 100
        self.assertAlmostEqual(r.over_limit_share, 20 / 50)
        r = table(log, ai=(30,), rtt=(0,)).iloc[0]
        self.assertEqual(r.over_limit_s, 0)             # 100 ms is not over the limit

    def test_a_quick_return_wastes_one_preparation(self):
        # C is predicted for 10 s, then the right server B: one wasted, one used
        log = play(trip(("A", 60), ("B", 20), nxt={t: "C" for t in range(10)}), always_move, Rules(20), servers(80))
        p = ss.preparations(log)
        self.assertEqual(list(p.edge), ["C", "B"])
        self.assertEqual((list(p.used), p.why.iat[0]), ([False, True], "choice_changed"))
        r = table(log).iloc[0]
        self.assertEqual((r.wasted, r.moves), (1, 1))

    def test_a_preparation_open_at_the_end_is_wasted(self):
        log = play(trip(("A", 30), nxt={20: "B"}), always_move, Rules(20), servers(30))
        p = ss.preparations(log)
        self.assertEqual((len(p), p.used.iat[0], p.why.iat[0]), (1, False, "trip_end"))

    def test_cost_uses_the_weights_of_0019(self):
        w = ss.load_config()["weights"]
        self.assertEqual(ss.cost({"interruption_s": 2, "over_limit_s": 1, "wasted": 3, "moves": 4}, w),
                         2 * 10 + 1 * 3 + 3 * 1 + 4 * 0.5)


class Interruption(unittest.TestCase):
    def test_switch_time(self):
        for case in ("runs", "stops"):
            log = play(trip(("A", 30), ("B", 20)), always_move, Rules(20, switch_s=2, case=case), servers(50))
            r = table(log, switch_s=2).iloc[0]
            self.assertEqual((r.interruption_s, r.interruption_switch_s, r.interruption_late_s), (2, 2, 0))

    def test_preparation_late(self):
        # 10 s warning, 25 s preparation: 15 s late when the AI stops; nothing lost when it keeps running
        log = play(trip(("A", 10), ("B", 40)), always_move, Rules(25, case="stops"), servers(50))
        r = table(log).iloc[0]
        self.assertEqual((r.interruption_s, r.interruption_late_s, r.interruption_full_s), (15, 15, 0))
        log = play(trip(("A", 10), ("B", 40)), always_move, Rules(25, case="runs"), servers(50))
        self.assertEqual(table(log).iloc[0].interruption_s, 0)

    def test_server_full(self):
        log = play(trip(("A", 40), ("B", 20)), always_move, Rules(20, case="stops"),
                   servers(60, full={("B", t) for t in range(60)}))
        r = table(log).iloc[0]
        self.assertEqual((r.interruption_s, r.interruption_full_s, r.interruption_late_s), (20, 20, 0))

    def test_the_split_adds_up(self):
        log = play(trip(("A", 10), ("B", 30), ("C", 30)), always_move, Rules(25, switch_s=1, case="stops"),
                   servers(70, full={("C", t) for t in range(40, 55)}))
        r = table(log, switch_s=1).iloc[0]
        self.assertEqual(r.interruption_s, r.interruption_switch_s + r.interruption_full_s + r.interruption_late_s)
        self.assertGreater(r.interruption_full_s, 0)
        self.assertGreater(r.interruption_late_s, 0)


class ResponseTime(unittest.TestCase):
    def test_quantile_of_equal_seconds_is_the_p95_of_edge_servers(self):
        for load, rtt in ((0.0, 0.0), (0.5, 10.0), (0.9, 20.0)):
            self.assertAlmostEqual(ss.quantile_ms(30, [load] * 4, rtt), float(es.response_p95_ms(30, load, rtt)), 6)

    def test_quantile_of_mixed_seconds(self):
        low, high = float(es.response_p95_ms(30, 0.1)), float(es.response_p95_ms(30, 0.9))
        mixed = ss.quantile_ms(30, [0.1, 0.9], 0.0)
        self.assertTrue(low < mixed < high)
        rng = np.random.default_rng(3)                  # check against drawn answer times
        draws = np.r_[rng.exponential(30 / 0.9, 200_000), rng.exponential(30 / 0.1, 200_000)]
        self.assertAlmostEqual(mixed / np.quantile(draws, 0.95), 1.0, places=2)

    def test_mean_response_is_that_of_edge_servers(self):
        self.assertAlmostEqual(float(ss.mean_response_ms(30, 0.5, 10)), float(es.response_ms(30, 0.5, 10)))

    def test_one_row_per_ai_speed_and_delay(self):
        log = play(trip(("A", 30), ("B", 20)), always_move, Rules(20), servers(50))
        t = table(log, ai=(8, 30, 50), rtt=(5, 10))
        self.assertEqual(len(t), 6)
        self.assertEqual(t.interruption_s.nunique(), 1)  # measures 1, 3, 4 do not depend on them


class Runs(unittest.TestCase):
    def test_averages_over_repeats_and_groups(self):
        a = play(trip(("A", 30), ("B", 20)), always_move, Rules(20, switch_s=1), servers(50)).assign(repeat=1)
        b = a.assign(repeat=2)
        c = play(trip(("A", 30), ("B", 20)), lambda s: None, Rules(20), servers(50)).assign(trip_id="y", repeat=1)
        log = pd.concat([a, b, c], ignore_index=True).assign(traffic=lambda d: np.where(d.trip_id == "x", "peak", "off"))
        t = ss.score(log, AREAS, 1, [30], [10], 100, by="traffic").set_index("group")
        self.assertEqual(t.loc["all", "runs"], 3)
        self.assertAlmostEqual(t.loc["all", "moves"], 2 / 3)
        self.assertEqual((t.loc["peak", "moves"], t.loc["off", "moves"]), (1, 0))

    def test_unknown_servers_stop(self):
        log = play(trip(("A", 30), ("B", 20)), lambda s: None, Rules(20), servers(50))
        with self.assertRaises(ValueError):
            ss.score(log, {}, 0, [30], [10], 100)

    def test_project_config_loads(self):
        cfg = ss.load_config()
        self.assertEqual(cfg["weights"], {"interruption_s": 10, "over_limit_s": 3, "wasted": 1, "moves": 0.5})
        self.assertEqual(cfg["quantile"], 0.95)


if __name__ == "__main__":
    unittest.main()
