"""Tests for the route helpers of scripts/sumo/make_detour_trips.py (Phase 4 task 10, #111), on a small made-up network."""
import re
import sys
import unittest
from pathlib import Path

for folder in ("sumo", "sim"):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / folder))
import make_detour_trips as dt  # noqa: E402
import make_trace_runs as mtr  # noqa: E402


class Edge:
    def __init__(self, shape):
        self.shape = shape

    def getShape(self):
        return self.shape

    def getLength(self):
        return sum(((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5 for (x1, y1), (x2, y2) in zip(self.shape[:-1], self.shape[1:]))


class Net:
    """Three straight roads along the x axis: a 0-100 m, b 100-300 m, c 300-400 m; d goes up from the end of b."""
    def __init__(self):
        self.edges = {"a": Edge([(0, 0), (100, 0)]), "b": Edge([(100, 0), (200, 0), (300, 0)]),
                      "c": Edge([(300, 0), (400, 0)]), "d": Edge([(300, 0), (300, 50)])}

    def getEdge(self, e):
        return self.edges[e]


NET = Net()


class RouteLength(unittest.TestCase):
    def test_from_the_departure_to_the_arrival_position(self):
        self.assertAlmostEqual(dt.route_length(NET, ["a", "b", "c"], 0, 100), 400)
        self.assertAlmostEqual(dt.route_length(NET, ["a", "b", "c"], 30, 50), 320)   # 70 + 200 + 50

    def test_one_road(self):
        self.assertAlmostEqual(dt.route_length(NET, ["b"], 20, 150), 130)


class PointAt(unittest.TestCase):
    def test_shares_of_the_route(self):
        self.assertEqual(dt.point_at(NET, ["a", "b", "c"], 0, 0.5), (1, 200.0, 0.0))    # middle of b, on its bend
        self.assertEqual(dt.point_at(NET, ["a", "b", "c"], 0, 0.125), (0, 50.0, 0.0))

    def test_counted_from_the_departure_position(self):
        # depart at 60 m on a: the route is 340 m long, half of it (170 m) ends at 230 m, on b
        k, x, y = dt.point_at(NET, ["a", "b", "c"], 60, 0.5)
        self.assertEqual(k, 1)
        self.assertAlmostEqual(x, 230.0)

    def test_the_end_of_the_route(self):
        self.assertEqual(dt.point_at(NET, ["a", "b", "c"], 0, 1.0)[0], 2)


class LeaveIndex(unittest.TestCase):
    def test_first_road_that_is_not_planned(self):
        self.assertEqual(dt.leave_index(["a", "b", "c"], ["a", "b", "d"]), 2)
        self.assertEqual(dt.leave_index(["a", "b", "c"], ["a", "x", "y", "c"]), 1)

    def test_same_route_or_a_shorter_one(self):
        self.assertEqual(dt.leave_index(["a", "b", "c"], ["a", "b", "c"]), 3)
        self.assertEqual(dt.leave_index(["a", "b", "c"], ["a", "b"]), 2)


class Teleported(unittest.TestCase):
    def test_vehicle_ids_from_the_warnings(self):
        path = Path(__file__).with_name("_teleport_test.log")
        path.write_text("Warning: Teleporting vehicle 'bg273'; junction collision with vehicle 'bg316', lane=':1_3_1'\n"
                        "Warning: Vehicle 'bg273' ends teleporting on edge '111', time=1356.00.\n"
                        "Warning: Teleporting vehicle 'amb04'; waited too long\n", encoding="utf-8")
        try:
            self.assertEqual(dt.teleported(path), ["amb04", "bg273"])
        finally:
            path.unlink()
        self.assertEqual(dt.teleported(path), [])                       # no log: nothing teleported


class RunNames(unittest.TestCase):
    def test_both_kinds_can_be_simulated(self):
        for kind in dt.KINDS:
            self.assertTrue(re.fullmatch(mtr.LEVEL_NAME, kind))
        self.assertFalse(re.fullmatch(mtr.LEVEL_NAME, "detour-s7"))


if __name__ == "__main__":
    unittest.main()
