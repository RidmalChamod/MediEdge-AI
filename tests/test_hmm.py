"""Unit tests for src/mediedge/hmm.py (Phase 3 task 3, #76), on small made-up data.

    python -m unittest discover tests
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mediedge import hmm  # noqa: E402

NAN = np.nan
SITES = ["A", "B", "C"]


def moves(*pairs, trip="t1"):
    return pd.DataFrame({"trip_id": trip, "from": [p[0] for p in pairs], "to": [p[1] for p in pairs]})


class Transitions(unittest.TestCase):
    def test_counts_rows_and_diagonal(self):
        A = hmm.transitions(moves(("A", "B"), ("A", "B"), ("A", "C")), SITES, alpha=0.0)
        self.assertAlmostEqual(A[0, 1], 2 / 3)
        self.assertAlmostEqual(A[0, 2], 1 / 3)
        self.assertTrue((np.diag(A) == 0).all())
        self.assertEqual(A[1].sum(), 0)                  # B never left and no alpha: no knowledge

    def test_alpha_keeps_unseen_moves_possible(self):
        A = hmm.transitions(moves(("A", "B")), SITES, alpha=0.1)
        self.assertGreater(A[0, 2], 0)
        np.testing.assert_allclose(A.sum(axis=1), 1.0)

    def test_unknown_sites_are_ignored(self):
        A = hmm.transitions(moves(("A", "Z"), ("A", "B")), SITES, alpha=0.0)
        self.assertEqual(A[0, 1], 1.0)

    def test_real_moves(self):
        lb = pd.DataFrame({"trip_id": ["t1", "t1", "t2"], "real": [1, 0, 1], "real_from": ["A", None, "B"],
                           "to_site": ["B", "A", "C"]})
        m = hmm.real_moves(lb, ["t1"])
        self.assertEqual(list(zip(m["from"], m["to"])), [("A", "B")])
        self.assertEqual(len(hmm.real_moves(lb)), 2)                     # ping-pong visits are not moves


class Signals(unittest.TestCase):
    def test_site_signal_is_best_cell_minus_serving(self):
        sinr = np.array([[10.0, 5.0, 12.0], [NAN, 6.0, NAN]])        # cells: A, B, B
        x = hmm.site_signal(sinr, np.array([0, 0]), np.array([0, 1, 1]), 2, floor_db=-30)
        np.testing.assert_allclose(x[0], [0.0, 2.0])
        np.testing.assert_allclose(x[1], [0.0, 2.0])                  # missing beacons keep their last value

    def test_never_heard_cell_uses_the_floor(self):
        sinr = np.array([[10.0, NAN]])
        x = hmm.site_signal(sinr, np.array([0]), np.array([0, 1]), 2, floor_db=-30)
        self.assertEqual(x[0, 1], -40.0)

    def test_top_keeps_only_the_strongest_other_sites(self):
        sinr = np.array([[10.0, 8.0, 2.0, -5.0]])                     # cells of sites A (serving), B, C, D
        x = hmm.site_signal(sinr, np.array([0]), np.array([0, 1, 2, 3]), 4, floor_db=-30, top=2)
        np.testing.assert_allclose(x[0], [0.0, -2.0, -8.0, -40.0])    # D is not in the 2 strongest: never heard
        x_all = hmm.site_signal(sinr, np.array([0]), np.array([0, 1, 2, 3]), 4, floor_db=-30, top=0)
        self.assertEqual(x_all[0, 3], -15.0)


class Filter(unittest.TestCase):
    A = hmm.transitions(moves(("A", "B"), ("A", "B"), ("A", "C"), ("B", "C"), ("C", "A")), SITES, alpha=0.1)

    def run_filter(self, cur, road, signal=None, **kw):
        n = len(cur)
        signal = np.zeros((n, 3)) if signal is None else signal
        return hmm.filter_trip(np.array(cur), signal, np.array(road), self.A, hmm.Params(**kw))

    def test_prior_alone_gives_the_usual_next_site(self):
        best, prob = self.run_filter([0] * 5, [-1] * 5, beta=0.0)
        self.assertTrue((best == 1).all())                            # from A, usually B
        self.assertAlmostEqual(prob[0], self.A[0, 1])

    def test_road_graph_moves_the_belief(self):
        best, prob = self.run_filter([0] * 10, [2] * 10, beta=0.0, road_ratio=20.0)
        self.assertEqual(best[-1], 2)                                 # the road says C
        self.assertGreater(prob[-1], prob[0])

    def test_never_predicts_the_current_site(self):
        best, _ = self.run_filter([0] * 5, [0] * 5, beta=0.0, road_ratio=20.0)   # road points at the current site
        self.assertTrue((best != 0).all())

    def test_belief_restarts_on_a_new_site(self):
        best, prob = self.run_filter([0, 0, 0, 1, 1], [2, 2, 2, -1, -1], beta=0.0, road_ratio=20.0)
        self.assertEqual(best[3], 2)                                  # from B, usually C
        self.assertAlmostEqual(prob[3], self.A[1, 2])

    def test_signal_moves_the_belief(self):
        sig = np.zeros((5, 3))
        sig[:, 2] = 6.0                                               # C much stronger than B
        best, _ = self.run_filter([0] * 5, [-1] * 5, signal=sig, beta=0.3)
        self.assertEqual(best[-1], 2)

    def test_probabilities_stay_valid(self):
        rng = np.random.default_rng(1)
        best, prob = self.run_filter(list(rng.integers(0, 3, 40)), list(rng.integers(-1, 3, 40)),
                                     signal=rng.normal(0, 5, (40, 3)), beta=0.2, road_ratio=3.0)
        self.assertTrue(((prob > 0) & (prob <= 1)).all())
        self.assertTrue((best >= 0).all())


class Output(unittest.TestCase):
    def test_time_from_road_then_trend(self):
        trend = np.array([[NAN, 20.0], [NAN, NAN]])
        t = hmm.predict_time(np.array([1, 1]), [{1: 8.0}, {}], trend)
        self.assertEqual(t[0], 8.0)                                   # on the route: road time
        self.assertTrue(np.isnan(t[1]))                               # neither: no time
        t = hmm.predict_time(np.array([1]), [{}], trend[:1])
        self.assertEqual(t[0], 20.0)                                  # not on the route: signal trend

    def test_tiers(self):
        self.assertEqual(list(hmm.tier(np.array([0.7, 0.6, 0.3, 0.1]), 0.6, 0.2)),
                         ["PREPARE", "PREPARE", "STANDBY", "monitor"])


class Checks(unittest.TestCase):
    A = hmm.transitions(moves(("A", "B"), ("A", "C"), ("B", "C"), ("C", "A")), SITES, alpha=0.1)

    def test_wrong_road_changes_the_next_site_and_its_route(self):
        cur = np.array([0, 0, 0, 1, 1])
        nxt = np.array([1, 1, 1, 2, -1])
        times = [{1: 9.0}, {1: 8.0}, {1: 7.0}, {2: 5.0}, {}]
        new, new_t = hmm.wrong_road(cur, nxt, times, self.A, share=1.0, rng=np.random.default_rng(0))
        self.assertTrue((new[:3] == 2).all())                         # from A, not B (right) and not A (current)
        self.assertEqual(new[3], 0)                                   # from B, not C and not B
        self.assertEqual(new[4], -1)                                  # nothing ahead stays nothing
        self.assertEqual(new_t[0], {2: 9.0})                          # the right site's time, only the wrong site
        np.testing.assert_array_equal(nxt, [1, 1, 1, 2, -1])          # inputs unchanged
        self.assertEqual(times[0], {1: 9.0})

    def test_wrong_road_share_zero_changes_nothing(self):
        cur, nxt = np.array([0, 0, 1]), np.array([1, 1, 2])
        times = [{1: 2.0}, {1: 1.0}, {2: 3.0}]
        new, new_t = hmm.wrong_road(cur, nxt, times, self.A, share=0.0, rng=np.random.default_rng(0))
        np.testing.assert_array_equal(new, nxt)
        self.assertEqual(new_t, times)

    def test_calibration_counts_right_per_bin(self):
        df = pd.DataFrame({"next_site": ["B", "B", "B", "C", None], "pred_site": ["B", "C", "B", "C", "B"],
                           "prob": [0.9, 0.85, 0.3, 0.35, 0.9]})
        c = hmm.calibration(df).set_index("bin")
        hi, mid = c.loc["(0.8, 1.0]"], c.loc["(0.2, 0.4]"]
        self.assertEqual(hi.seconds, 2)                               # the row without a next site is left out
        self.assertAlmostEqual(hi.right, 0.5)
        self.assertEqual(mid.seconds, 2)
        self.assertAlmostEqual(mid.right, 1.0)


class Phase4(unittest.TestCase):
    SITE_EDGE = np.array([0, 0, 1, 2])                                 # sites A, B on E0; C on E1; D on E2

    def test_edge_probability_is_the_sum_of_its_sites(self):
        belief = np.array([[0.0, 0.3, 0.4, 0.3], [0.0, 0.7, 0.2, 0.1]])  # current site A (E0)
        nxt, p, same = hmm.edge_forecast(belief, np.array([0, 0]), self.SITE_EDGE, 3)
        self.assertEqual(list(nxt), [1, 1])                           # E1 most likely among the other servers
        np.testing.assert_allclose(p, [0.4, 0.2])
        np.testing.assert_allclose(same, [0.3, 0.7])                  # next site B: stays on E0

    def test_edge_runs_join_sites_of_one_server(self):
        runs = hmm.edge_runs([(0, 0.0), (1, 5.0), (2, 12.0), (2, 20.0), (3, 30.0)], self.SITE_EDGE)
        self.assertEqual(runs, [(0, 0.0), (1, 12.0), (2, 30.0)])

    def test_edge_runs_skip_bounces_on_the_route(self):
        seq = [(0, 0.0), (2, 20.0), (3, 26.0), (2, 30.0), (3, 60.0), (0, 90.0)]   # E0, E1, E2 for 4 s, E1, E2, E0
        self.assertEqual(hmm.edge_runs(seq, self.SITE_EDGE, min_s=10), [(0, 0.0), (1, 20.0), (2, 60.0), (0, 90.0)])
        self.assertEqual(len(hmm.edge_runs(seq, self.SITE_EDGE)), 6)          # off: every area kept

    def test_stay_forecast(self):
        runs = [(0, 0.0), (1, 12.0), (2, 30.0)]
        self.assertEqual(hmm.stay_forecast(runs, 0, 1, end_t=80.0), (12.0, 18.0, 2, False))
        t, stay, after, open_ = hmm.stay_forecast(runs, 0, 2, end_t=80.0)   # the last area: the route ends there
        self.assertEqual((t, stay, after, open_), (30.0, 50.0, -1, True))
        t, stay, after, open_ = hmm.stay_forecast(runs, 0, 5, end_t=80.0)   # not on the route
        self.assertTrue(np.isnan(t) and np.isnan(stay) and after == -1 and not open_)

    def test_stay_forecast_skips_the_current_server(self):
        self.assertTrue(np.isnan(hmm.stay_forecast([(0, 0.0), (1, 9.0)], 0, 0, end_t=20.0)[0]))

    def test_filter_can_keep_the_belief(self):
        A = hmm.transitions(moves(("A", "B"), ("A", "C")), SITES, alpha=0.1)
        best, prob, b = hmm.filter_trip(np.array([0, 0, 1]), np.zeros((3, 3)), np.array([-1, 2, -1]), A,
                                        hmm.Params(beta=0.0, road_ratio=3.0), keep_belief=True)
        np.testing.assert_allclose(b.sum(axis=1), 1.0)
        np.testing.assert_allclose(b.max(axis=1), prob)
        self.assertEqual(b[0, 0], 0.0)                                # never the current site


class Config(unittest.TestCase):
    def test_project_config_loads(self):
        cfg = hmm.load_config()
        self.assertTrue(cfg["beta"] and cfg["road_ratio"])

    def test_bad_config_stops(self):
        cfg = json.loads(hmm.CONFIG_FILE.read_text(encoding="utf-8"))
        for bad in ({"road_ratio": 3.0}, {"road_ratio": [0.5]}, {"wrong_road_share": 2}, {"top_sites": -1}, {"eps": None}):
            with tempfile.TemporaryDirectory() as d:
                p = Path(d) / "h.json"
                c = {**cfg, **bad}
                if bad.get("eps", 0) is None:
                    del c["eps"]
                p.write_text(json.dumps(c), encoding="utf-8")
                with self.assertRaises(ValueError):
                    hmm.load_config(p)


if __name__ == "__main__":
    unittest.main()
