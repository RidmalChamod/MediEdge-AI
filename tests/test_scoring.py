"""Unit tests for src/mediedge/scoring.py (Phase 3 task 2, #75), on small made-up trips.

    python -m unittest discover tests
"""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mediedge.scoring import (edge_of, events, prepare, score, seed_folds, trips_file_for,  # noqa: E402
                              truth_table)

NAN = np.nan


def labels(*changes):
    """changes: (trip, t, from, to, real)."""
    return pd.DataFrame([{"trip_id": tr, "t_trip_s": t, "from_site": f, "to_site": to, "real": r}
                         for tr, t, f, to, r in changes],
                        columns=["trip_id", "t_trip_s", "from_site", "to_site", "real"])


def trips(*rows):
    """rows: (trip, duration, first_site[, traffic, seed])."""
    out = []
    for r in rows:
        tr, n, first = r[:3]
        traffic, seed = (r[3], r[4]) if len(r) > 3 else ("offpeak", 1)
        out.append({"trip_id": tr, "traffic": traffic, "seed": seed, "duration_s": n, "first_site": first})
    return pd.DataFrame(out)


def perfect(truth):
    """A predictor that always knows the next real site change."""
    return pd.DataFrame({"trip_id": truth.trip_id, "t_trip_s": truth.t_trip_s,
                         "pred_site": truth.next_site, "pred_in_s": truth.next_in_s})


def pred(trip, n, site=None, in_s=NAN):
    """The same prediction in every second of a trip."""
    return pd.DataFrame({"trip_id": trip, "t_trip_s": np.arange(n), "pred_site": site,
                         "pred_in_s": in_s if np.isscalar(in_s) else np.asarray(in_s, dtype=float)})


# one trip: A for 0-9, B from 10, C from 20, 30 s long
L1 = labels(("t1", 10, "A", "B", 1), ("t1", 20, "B", "C", 1))
T1 = trips(("t1", 30, "A"))
GROUP = {"B": "G", "C": "G"}            # B and C share one edge server


class TruthTable(unittest.TestCase):
    def test_next_change_and_seconds(self):
        t = truth_table(L1, T1).set_index("t_trip_s")
        self.assertEqual(len(t), 30)
        self.assertEqual((t.cur_site[0], t.next_site[0], t.next_in_s[0]), ("A", "B", 10))
        self.assertEqual((t.cur_site[9], t.next_in_s[9]), ("A", 1))
        self.assertEqual((t.cur_site[10], t.next_site[10], t.next_in_s[10]), ("B", "C", 10))
        self.assertTrue(np.isnan(t.next_in_s[25]))      # no change after 20
        self.assertTrue(pd.isna(t.next_site[25]))

    def test_change_inside_edge_group_is_not_a_migration(self):
        t = truth_table(L1, T1, edge_map=GROUP).set_index("t_trip_s")
        self.assertEqual((t.cur_edge[0], t.next_edge[0], t.next_edge_in_s[0]), ("E-A", "G", 10))
        self.assertEqual(t.cur_edge[15], "G")
        self.assertTrue(np.isnan(t.next_edge_in_s[15]))  # B -> C stays on G

    def test_real_moves_skip_bounces(self):
        lb = labels(("t1", 10, "A", "B", 0), ("t1", 13, "B", "A", 0), ("t1", 20, "A", "C", 1))
        real = truth_table(lb, T1, "real").set_index("t_trip_s")
        every = truth_table(lb, T1, "all").set_index("t_trip_s")
        self.assertEqual((real.next_site[0], real.next_in_s[0]), ("C", 20))
        self.assertEqual(real.cur_site[11], "A")         # the bounce to B is ignored
        self.assertEqual((every.next_site[0], every.next_in_s[0]), ("B", 10))
        self.assertEqual(every.cur_site[11], "B")

    def test_trip_without_change(self):
        t = truth_table(labels(), trips(("t2", 5, "A")))
        self.assertEqual(list(t.cur_site), ["A"] * 5)
        self.assertTrue(t.next_in_s.isna().all())


class Scores(unittest.TestCase):
    def test_perfect_predictor(self):
        truth = truth_table(L1, T1)
        s = score(prepare(perfect(truth), truth), "site", horizon_s=60)
        self.assertEqual((s["changes"], s["seen"], s["right"], s["time_err_median_s"]), (2, 1.0, 1.0, 0.0))
        self.assertEqual((s["missed"], s["false_alarm"]), (0.0, 0.0))
        ev = events(prepare(perfect(truth), truth))
        self.assertEqual(list(ev.lead_s), [10, 10])      # warned from 0-9 and from 10-19

    def test_no_prediction_misses_everything(self):
        truth = truth_table(L1, T1)
        s = score(prepare(pred("t1", 30), truth))
        self.assertEqual((s["seen"], s["missed"], s["false_alarm"]), (0.0, 1.0, 0.0))
        self.assertTrue(np.isnan(s["right"]))

    def test_missing_rows_count_as_no_prediction(self):
        truth = truth_table(L1, T1)
        p = perfect(truth)
        s = score(prepare(p[p.t_trip_s >= 5], truth))   # nothing for seconds 0-4
        self.assertEqual(s["rows"], 30)
        self.assertEqual(s["seen"], 15 / 20)            # 20 seconds have a change within 60 s; 0-4 not warned

    def test_wrong_site_and_time_error(self):
        truth = truth_table(L1, T1)
        p = pred("t1", 30, "C", 12.0)                    # always "C in 12 s"
        s = score(prepare(p, truth), horizon_s=60)
        self.assertEqual(s["seen"], 1.0)                 # seconds 0-19 have a change within 60 s
        self.assertEqual(s["right"], 0.5)                # right only in 10-19 (next is C there)
        self.assertEqual(s["time_err_median_s"], 6.5)    # |12 - (10 - t)| for 0-9, |12 - (20 - t)| for 10-19
        ev = events(prepare(p, truth)).set_index("change_t")
        self.assertEqual(ev.lead_s[10], 0)               # B was never predicted
        self.assertEqual(ev.lead_s[20], 10)              # C predicted in 10-19

    def test_lead_needs_an_unbroken_run(self):
        truth = truth_table(L1, T1)
        p = perfect(truth)
        p.loc[p.t_trip_s == 7, "pred_site"] = None       # a gap 3 s before the change at 10
        lead = events(prepare(p, truth)).set_index("change_t").lead_s
        self.assertEqual(lead[10], 2)

    def test_horizon_limits_what_counts(self):
        truth = truth_table(L1, T1)
        s = score(prepare(perfect(truth), truth), horizon_s=5)
        self.assertEqual(s["seen"], 1.0)
        self.assertEqual(list(events(prepare(perfect(truth), truth), horizon_s=5).lead_s), [5, 5])

    def test_false_alarm(self):
        tr = trips(("t2", 200, "A"))
        truth = truth_table(labels(), tr)
        s = score(prepare(pred("t2", 200, "B", 30.0), truth), horizon_s=60)
        self.assertEqual((s["changes"], s["false_alarm"]), (0, 1.0))

    def test_min_prob_drops_unsure_predictions(self):
        truth = truth_table(L1, T1)
        p = perfect(truth).assign(prob=0.1)
        self.assertEqual(score(prepare(p, truth, min_prob=0.5))["seen"], 0.0)
        self.assertEqual(score(prepare(p, truth, min_prob=0.05))["seen"], 1.0)


class EdgeLevel(unittest.TestCase):
    def test_site_change_inside_group_is_not_scored_as_migration(self):
        truth = truth_table(L1, T1, edge_map=GROUP)
        df = prepare(perfect(truth), truth, edge_map=GROUP)
        site, edge = score(df, "site"), score(df, "edge")
        self.assertEqual(site["changes"], 2)
        self.assertEqual(edge["changes"], 1)             # only A -> B changes the edge server
        self.assertEqual((edge["seen"], edge["right"], edge["missed"]), (1.0, 1.0, 0.0))
        self.assertEqual(edge["false_alarm"], 0.0)      # "C in 10 s" from B is not a migration alarm
        self.assertTrue(df[df.t_trip_s >= 10].pred_edge.isna().all())

    def test_without_map_edge_equals_site(self):
        truth = truth_table(L1, T1)
        df = prepare(perfect(truth), truth)
        self.assertEqual(score(df, "site")["changes"], score(df, "edge")["changes"])

    def test_predictor_can_give_its_own_edge_columns(self):
        truth = truth_table(L1, T1, edge_map=GROUP)
        p = perfect(truth).assign(pred_edge="G", pred_edge_in_s=5.0)
        df = prepare(p, truth, edge_map=GROUP)
        self.assertTrue((df.pred_edge == "G").all())

    def test_min_prob_clears_own_edge_columns(self):
        truth = truth_table(L1, T1, edge_map=GROUP)
        p = perfect(truth).assign(prob=0.1, pred_edge="G", pred_edge_in_s=5.0)
        df = prepare(p, truth, edge_map=GROUP, min_prob=0.5)
        self.assertTrue(df.pred_edge.isna().all())
        self.assertTrue(df.pred_edge_in_s.isna().all())
        self.assertEqual(score(df, "edge")["seen"], 0.0)
        kept = prepare(p, truth, edge_map=GROUP, min_prob=0.05)
        self.assertTrue((kept.pred_edge == "G").all())

    def test_edge_of(self):
        self.assertEqual(edge_of("B", GROUP), "G")
        self.assertEqual(edge_of("A", GROUP), "E-A")
        self.assertIsNone(edge_of(None, GROUP))


class Inputs(unittest.TestCase):
    def test_bad_predictions_stop(self):
        truth = truth_table(L1, T1)
        with self.assertRaises(ValueError):
            prepare(pd.DataFrame({"trip_id": ["t1"], "t_trip_s": [0]}), truth)          # missing columns
        with self.assertRaises(ValueError):
            prepare(pred("nope", 3), truth)                                             # unknown trip
        with self.assertRaises(ValueError):
            prepare(pd.concat([pred("t1", 3), pred("t1", 3)]), truth)                  # duplicate seconds
        with self.assertRaises(ValueError):
            truth_table(L1, T1, moves="some")

    def test_only_predicted_trips_are_scored(self):
        tr = trips(("t1", 30, "A"), ("t2", 50, "A"))
        truth = truth_table(L1, tr)
        self.assertEqual(score(prepare(perfect(truth[truth.trip_id == "t1"]), truth))["rows"], 30)

    def test_trips_file_name(self):
        self.assertEqual(trips_file_for("x/site_labels_isd800_a3.csv").name, "site_labels_trips_isd800_a3.csv")
        with self.assertRaises(ValueError):
            trips_file_for("x/other.csv")


class SeedFolds(unittest.TestCase):
    def test_whole_seed_held_out_for_every_traffic_level(self):
        tr = trips(("off-s1", 5, "A", "offpeak", 1), ("peak-s1", 5, "A", "peak", 1),
                   ("off-s2", 5, "A", "offpeak", 2), ("peak-s5", 5, "A", "peak", 5))
        folds = {s: (set(a), set(b)) for s, a, b in seed_folds(tr)}
        self.assertEqual(sorted(folds), [1, 2, 5])        # any number of seeds
        train, test = folds[1]
        self.assertEqual(test, {"off-s1", "peak-s1"})
        self.assertFalse(train & test)
        self.assertEqual(train | test, set(tr.trip_id))


if __name__ == "__main__":
    unittest.main()
