"""Unit tests for src/mediedge/coverage.py (Phase 3 task 4, #77), on small made-up trips.

    python -m unittest discover tests
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mediedge import coverage  # noqa: E402


def trip(*parts):
    """('A', 30), ('B', 5), ... -> per-second t and site."""
    site = [s for s, n in parts for _ in range(n)]
    return np.arange(len(site)), np.array(site, dtype=object)


class SiteStays(unittest.TestCase):
    def test_entry_exit_and_dwell(self):
        s = coverage.site_stays(*trip(("A", 30), ("B", 40), ("C", 20)), min_visit_s=10)
        self.assertEqual(list(s.unit), ["A", "B", "C"])
        self.assertEqual(list(s.entry_s), [0, 30, 70])
        self.assertEqual(list(s.exit_s), [29, 69, 89])
        self.assertEqual(list(s.dwell_s), [30, 40, 20])
        self.assertEqual(list(s["first"]), [True, False, False])
        self.assertEqual(list(s["last"]), [False, False, True])

    def test_a_bounce_is_not_a_stay(self):
        # A, a 3 s bounce to B, back to A, then C: the stays are A and C; the move to C at its first second
        s = coverage.site_stays(*trip(("A", 20), ("B", 3), ("A", 20), ("C", 15)), min_visit_s=10)
        self.assertEqual(list(s.unit), ["A", "C"])
        self.assertEqual(list(s.entry_s), [0, 43])
        self.assertEqual(s.dwell_s.sum(), 58)                 # the bounce counts in the stay before it

    def test_short_pass_through_belongs_to_the_stay_before(self):
        # A, 4 s on B, then C: one move A -> C, at the first second on C (as the labels)
        s = coverage.site_stays(*trip(("A", 20), ("B", 4), ("C", 20)), min_visit_s=10)
        self.assertEqual(list(s.unit), ["A", "C"])
        self.assertEqual(list(s.entry_s), [0, 24])

    def test_short_first_and_last_visits_are_kept(self):
        s = coverage.site_stays(*trip(("A", 3), ("B", 30), ("C", 4)), min_visit_s=10)
        self.assertEqual(list(s.unit), ["A", "B", "C"])

    def test_one_site_trip(self):
        s = coverage.site_stays(*trip(("A", 50)), min_visit_s=10)
        self.assertEqual(len(s), 1)
        self.assertTrue(s["first"].iat[0] and s["last"].iat[0])

    def test_trace_starting_late(self):
        t, site = trip(("A", 20), ("B", 20))
        s = coverage.site_stays(t + 3, site, min_visit_s=10)
        self.assertEqual(s.entry_s.iat[0], 3)
        self.assertEqual(s.dwell_s.sum(), 40)


class EdgeStays(unittest.TestCase):
    def test_sites_on_one_server_are_one_stay(self):
        s = coverage.site_stays(*trip(("A", 30), ("B", 40), ("C", 20)), min_visit_s=10)
        e = coverage.edge_stays(s, {"A": "E1", "B": "E1", "C": "E2"})
        self.assertEqual(list(e.unit), ["E1", "E2"])
        self.assertEqual(list(e.entry_s), [0, 70])
        self.assertEqual(list(e.dwell_s), [70, 20])

    def test_sites_not_in_the_map_keep_their_own_server(self):
        s = coverage.site_stays(*trip(("A", 30), ("B", 30)), min_visit_s=10)
        self.assertEqual(list(coverage.edge_stays(s, {}).unit), ["E-A", "E-B"])


class Short(unittest.TestCase):
    def test_v3_rule(self):
        self.assertEqual(coverage.min_dwell(None, 5, 15), 15)       # not measured: the floor
        self.assertEqual(coverage.min_dwell(5, 5, 15), 15)
        self.assertEqual(coverage.min_dwell(20, 5, 15), 30)

    def test_only_stays_between_moves_can_be_short(self):
        s = coverage.site_stays(*trip(("A", 5), ("B", 12), ("C", 30), ("D", 8)), min_visit_s=5)
        short = coverage.mark_short(s, 15)
        self.assertEqual(list(short), [False, True, False, False])  # A first, D last: never short

    def test_short_for_the_test_preparation_times(self):
        s = coverage.site_stays(*trip(("A", 30), ("B", 12), ("C", 25), ("D", 30)), min_visit_s=10)
        t = coverage.short_for(s, [5, 20], 5, 15).set_index("prep_time_s")
        self.assertEqual(t.loc[5, "short"], 1)                      # B under 15 s
        self.assertEqual(t.loc[20, "short"], 2)                     # B and C under 30 s
        self.assertEqual(t.loc[20, "stays"], 2)


class NextStays(unittest.TestCase):
    def test_the_real_next_stay_for_each_second(self):
        s = coverage.edge_stays(coverage.site_stays(*trip(("A", 30), ("B", 40), ("C", 20)), min_visit_s=10),
                                {"A": "E1", "B": "E2", "C": "E3"})
        n = coverage.next_stays(s, np.array([0, 29, 30, 75, 89]))
        self.assertEqual(list(n.real_next[:2]), ["E2", "E2"])
        self.assertEqual(list(n.real_in_s[:2]), [30, 1])
        self.assertEqual(n.real_dwell_s.iat[0], 40)
        self.assertEqual(n.real_after.iat[0], "E3")
        self.assertEqual(n.real_next.iat[2], "E3")                    # on E2 from second 30: next is E3
        self.assertTrue(n.real_last.iat[2])
        self.assertNotIsInstance(n.real_next.iat[4], str)             # nothing after the last stay


class Config(unittest.TestCase):
    def test_project_config_loads(self):
        cfg = coverage.load_config()
        self.assertIsNone(cfg["prep_time_s"])

    def test_bad_config_stops(self):
        cfg = json.loads(coverage.CONFIG_FILE.read_text(encoding="utf-8"))
        for bad in ({"prep_time_s": -1}, {"min_visit_s": 0}, {"floor_s": None}):
            with tempfile.TemporaryDirectory() as d:
                p = Path(d) / "c.json"
                c = {**cfg, **bad}
                if bad.get("floor_s", 0) is None:
                    del c["floor_s"]
                p.write_text(json.dumps(c), encoding="utf-8")
                with self.assertRaises(ValueError):
                    coverage.load_config(p)


if __name__ == "__main__":
    unittest.main()
