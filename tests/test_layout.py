"""Unit tests for the tower grid (tower_layout.py) and the edge-server groups (make_edge_groups.py).

    python -m unittest discover tests
"""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "sim"))
from make_edge_groups import GATE_UTM, HOSPITAL_EDGE, edge_groups  # noqa: E402
from tower_layout import hex_grid  # noqa: E402

GATE = np.array(GATE_UTM)


def grid(isd=800.0):
    x, y = GATE
    return hex_grid(x - 2400, y - 2400, x + 1900, y + 2300, isd, anchor=(x, y))


class TestHexGrid(unittest.TestCase):
    def test_default_is_centred_on_the_box(self):
        pts = hex_grid(0, 0, 4000, 4000, 1732)
        self.assertEqual(np.hypot(*(pts - [2000, 2000]).T).min(), 0)

    def test_anchor_is_a_site_and_spacing_holds(self):
        pts = grid()
        self.assertEqual(np.hypot(*(pts - GATE).T).min(), 0)
        for p in pts:
            self.assertAlmostEqual(np.sort(np.hypot(*(pts - p).T))[1], 800, places=6)

    def test_all_sites_are_inside_the_box(self):
        lo, hi = grid().min(axis=0), grid().max(axis=0)
        self.assertTrue((lo >= GATE - 2400).all() and (hi <= GATE + [1900, 2300]).all())


class TestEdgeGroups(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        xy = grid()
        cls.sites = pd.DataFrame({"site_id": [f"M{i:02d}" for i in range(1, len(xy) + 1)],
                                  "utm_x": xy[:, 0], "utm_y": xy[:, 1]})
        cls.groups = edge_groups(cls.sites, 9)

    def test_every_site_has_one_edge(self):
        self.assertEqual(self.groups.site_id.tolist(), self.sites.site_id.tolist())
        self.assertEqual(self.groups.edge_id.nunique(), 9)

    def test_hospital_is_alone(self):
        h = self.groups[self.groups.edge_id == HOSPITAL_EDGE].merge(self.sites, on="site_id")
        self.assertEqual(len(h), 1)
        self.assertEqual((h.utm_x[0], h.utm_y[0]), tuple(GATE))

    def test_sizes_differ_by_at_most_one(self):
        n = self.groups[self.groups.edge_id != HOSPITAL_EDGE].edge_id.value_counts()
        self.assertLessEqual(n.max() - n.min(), 1)

    def test_same_result_every_time(self):
        self.assertTrue(edge_groups(self.sites, 9).equals(self.groups))


if __name__ == "__main__":
    unittest.main()
