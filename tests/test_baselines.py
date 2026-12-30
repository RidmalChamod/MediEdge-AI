"""Unit tests for src/mediedge/baselines.py and preparations.py (#67, #78), on small made-up trips.

    python -m unittest discover tests
"""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mediedge import baselines as bl  # noqa: E402
from mediedge.preparations import f1, preparations, summary  # noqa: E402
from mediedge.scoring import prepare, truth_table  # noqa: E402

NAN = np.nan
CELL_SITES = np.array(["A", "A", "B", "C"], dtype=object)


class Baselines(unittest.TestCase):
    def test_b0_never_predicts(self):
        self.assertTrue(bl.a3_only(4).pred_site.isna().all())

    def test_b1_nearest_other_site(self):
        sites = pd.DataFrame({"utm_x": [0.0, 100.0, 300.0], "utm_y": 0.0}, index=["A", "B", "C"])
        xy = np.array([[10.0, 0.0], [90.0, 0.0], [90.0, 0.0], [250.0, 0.0]])
        p = bl.nearest_tower(xy, ["A", "A", "B", "B"], sites)
        self.assertEqual(list(p.pred_site), ["B", "B", "A", "C"])      # never the serving site
        self.assertEqual(list(p.pred_in_s), [0.0] * 4)

    def test_b2_strongest_other_site(self):
        sinr = np.array([[NAN] * 4, [20, 19, 5, 7], [20, 19, 9, NAN], [20, 19, 9, 3]])
        p = bl.strongest_signal(sinr, CELL_SITES, ["A"] * 4)
        self.assertTrue(pd.isna(p.pred_site[0]) and np.isnan(p.pred_in_s[0]))   # no beacon yet
        # A's second cell is stronger but on the serving site; in row 2, C keeps its last value 7
        self.assertEqual(list(p.pred_site[1:]), ["C", "B", "B"])

    def test_b3_time_to_the_margin(self):
        t = np.arange(10.0)
        # serving flat at 20; B rises 1 dB/s from 3; C is stronger but flat
        sinr = np.column_stack([np.full(10, 20.0), np.full(10, 0.0), 3 + t, np.full(10, 15.0)])
        p = bl.a3_trend(sinr, CELL_SITES, np.zeros(10, dtype=int), 3.0, 0, window_s=5, max_s=120)
        self.assertTrue(p.pred_site[:2].isna().all())                  # too few seconds for a trend
        self.assertEqual(set(p.pred_site[2:]), {"B"})                  # B2 would say C
        self.assertAlmostEqual(p.pred_in_s[9], 20 + 3 - 12)            # B is at 12, needs 23, 1 dB/s
        self.assertAlmostEqual(
            bl.a3_trend(sinr, CELL_SITES, np.zeros(10, dtype=int), 3.0, 2, 5, 120).pred_in_s[9], 13)   # + ttt

    def test_b3_silent_when_nothing_closes_in(self):
        sinr = np.column_stack([np.arange(10.0) + 10, np.zeros(10), np.zeros(10), np.zeros(10)])
        self.assertTrue(bl.a3_trend(sinr, CELL_SITES, np.zeros(10, dtype=int), 3.0, 0, 5, 120).pred_site.isna().all())

    def test_b3_ignores_other_cells_of_the_serving_site(self):
        t = np.arange(10.0)
        sinr = np.column_stack([np.full(10, 20.0), 10 + t, np.zeros(10), np.zeros(10)])
        self.assertTrue(bl.a3_trend(sinr, CELL_SITES, np.zeros(10, dtype=int), 3.0, 0, 5, 120).pred_site.isna().all())

    def test_b3_uses_the_past_only(self):
        rng = np.random.default_rng(1)
        sinr = rng.normal(10, 5, (40, 4)).cumsum(axis=0) / 5
        args = (CELL_SITES, np.zeros(40, dtype=int), 3.0, 0, 5, 120)
        full = bl.a3_trend(sinr, *args)
        cut = bl.a3_trend(sinr[:20], CELL_SITES, np.zeros(20, dtype=int), 3.0, 0, 5, 120)
        pd.testing.assert_frame_equal(full[:20], cut)

    def test_slope_matches_polyfit(self):
        y = np.random.default_rng(2).normal(size=(12, 2))
        s = bl.slopes(y, 5)
        self.assertAlmostEqual(s[11, 1], np.polyfit(np.arange(6), y[6:12, 1], 1)[0])
        self.assertAlmostEqual(s[3, 0], np.polyfit(np.arange(4), y[:4, 0], 1)[0])      # start of the trip
        y[:4, 0] = NAN                                                                 # beacon heard late
        s = bl.slopes(y, 5)
        self.assertTrue(np.isnan(s[5, 0]))
        self.assertAlmostEqual(s[7, 0], np.polyfit(np.arange(4), y[4:8, 0], 1)[0])


def case(n, changes, first="A", edge_map=None):
    """Truth of one trip. changes: (second, from, to)."""
    lb = pd.DataFrame([{"trip_id": "t", "t_trip_s": t, "from_site": f, "to_site": to, "real": 1}
                       for t, f, to in changes], columns=["trip_id", "t_trip_s", "from_site", "to_site", "real"])
    tr = pd.DataFrame([{"trip_id": "t", "traffic": "peak", "seed": 1, "duration_s": n, "first_site": first}])
    return truth_table(lb, tr, edge_map=edge_map)


def said(n, *spans, **extra):
    """Predictions of one trip. spans: (first second, last second, site, in_s)."""
    p = pd.DataFrame({"trip_id": "t", "t_trip_s": np.arange(n), "pred_site": None, "pred_in_s": NAN})
    p["pred_site"] = p.pred_site.astype(object)
    for a, b, site, in_s in spans:
        p.loc[a:b, "pred_site"], p.loc[a:b, "pred_in_s"] = site, in_s
    return p.assign(**extra)


class NoQuickReturn(unittest.TestCase):
    """B4b (decision 0018): drop a prediction of the edge server left at most w seconds ago."""

    def test_last_left_uses_only_the_past(self):
        left, since = bl.last_left(["E1", "E1", "E2", "E2", "E2", "E3"], [0, 1, 2, 3, 4, 5])
        self.assertEqual(list(left), [None, None, "E1", "E1", "E1", "E2"])
        self.assertEqual(list(since), [np.inf, np.inf, 0, 1, 2, 0])

    def test_a_quick_bounce_counts_as_a_change(self):
        left, _ = bl.last_left(["E1", "E2", "E1", "E1"], [0, 1, 2, 3])
        self.assertEqual(list(left), [None, "E1", "E2", "E2"])

    def test_filter_drops_only_the_edge_just_left(self):
        left = np.array([None, "E1", "E1", "E1"], dtype=object)
        since = np.array([np.inf, 0, 2, 12])
        pred = np.array(["E1", "E1", "E3", "E1"], dtype=object)
        self.assertEqual(list(bl.no_quick_return(pred, left, since, 10)), [True, False, True, True])
        self.assertTrue(bl.no_quick_return(pred, left, since, 0).sum() == 4)   # w = 0: plain B4

    def test_no_prediction_stays_no_prediction(self):
        keep = bl.no_quick_return(np.array([None], dtype=object), np.array([None], dtype=object), [1.0], 10)
        self.assertTrue(keep[0])


class Preparations(unittest.TestCase):
    def run_case(self, truth, pred, edge_map=None, **kw):
        return preparations(prepare(pred, truth, edge_map), **kw)

    def test_used_lead_and_interruption(self):
        truth = case(100, [(50, "A", "B")])
        preps, migs = self.run_case(truth, said(100, (38, 49, "B", 10)))
        self.assertEqual((list(preps.used), list(migs.lead_s)), ([True], [12]))
        s = summary(preps, migs, n_trips=2, prep_times_s=(5, 30), switch_s=1.0)
        self.assertEqual((s["wasted"], s["missed"], s["accuracy"]), (0.0, 0.0, 1.0))
        self.assertEqual((s["interruption_5s"], s["interruption_30s"]), (0.5, 9.5))   # (0 + 1) / 2, (18 + 1) / 2

    def test_no_prediction(self):
        preps, migs = self.run_case(case(100, [(50, "A", "B")]), said(100))
        s = summary(preps, migs, 1)
        self.assertEqual((s["missed"], s["preparations"], s["interruption_20s"]), (1.0, 0, 20.0))
        self.assertTrue(np.isnan(s["wasted"]))
        self.assertEqual(f1(preps, migs), 0.0)

    def test_gap_is_one_preparation_and_late_arrival_is_not_wasted(self):
        truth = case(200, [(100, "A", "B")])
        preps, migs = self.run_case(truth, said(200, (10, 12, "B", 60), (40, 41, "B", 5)))
        self.assertEqual((len(preps), list(migs.lead_s)), (1, [90]))   # last said at 41, arrives 59 s later

    def test_wasted_60_s_after_the_last_second(self):
        for change, used in ((101, True), (102, False)):               # last said at 41
            preps, migs = self.run_case(case(200, [(change, "A", "B")]), said(200, (40, 41, "B", 5)))
            self.assertEqual((list(preps.used), list(migs.prepared)), ([used], [used]))

    def test_new_preparation_after_a_wasted_one(self):
        truth = case(200, [(150, "A", "B")])
        preps, migs = self.run_case(truth, said(200, (10, 10, "B", 5), (140, 149, "B", 5)))
        self.assertEqual((list(preps.used), list(migs.lead_s)), ([False, True], [10]))

    def test_wrong_edge_is_wasted_also_at_the_end_of_the_trip(self):
        preps, migs = self.run_case(case(60, [(50, "A", "B")]), said(60, (30, 49, "C", 5)))
        self.assertEqual((list(preps.used), list(migs.prepared)), ([False], [False]))

    def test_beyond_the_horizon_or_unsure_is_no_preparation(self):
        truth = case(100, [(50, "A", "B")])
        self.assertEqual(len(self.run_case(truth, said(100, (0, 49, "B", 61)))[0]), 0)
        self.assertEqual(len(self.run_case(truth, said(100, (0, 49, "B", 5), prob=0.59))[0]), 0)
        self.assertEqual(len(self.run_case(truth, said(100, (0, 49, "B", 5), prob=0.60))[0]), 1)

    def test_move_inside_an_edge_group_is_not_prepared(self):
        g = {"A": "G", "B": "G"}
        preps, migs = self.run_case(case(100, [(50, "A", "B")], edge_map=g), said(100, (0, 49, "B", 5)), g)
        self.assertEqual((len(preps), len(migs)), (0, 0))

    def test_going_back_needs_a_new_preparation(self):
        truth = case(100, [(30, "A", "B"), (60, "B", "A")])
        preps, migs = self.run_case(truth, said(100, (20, 29, "B", 5), (45, 59, "A", 5)))
        self.assertEqual((list(preps.used), list(migs.lead_s)), ([True, True], [10, 15]))


if __name__ == "__main__":
    unittest.main()
