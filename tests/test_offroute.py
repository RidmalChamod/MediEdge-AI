"""Tests for the trips that leave the planned route (Phase 4 task 10, #111): the road graph's destination and the second
from which a hospital-change trip is "told" (scripts/sim/predict_hmm.py)."""
import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts" / "sim"))
from mediedge import road_graph as rg  # noqa: E402
import predict_hmm as ph  # noqa: E402


class Edge:
    def __init__(self, eid, length=100.0):
        self.eid, self.length = eid, length

    def getID(self):
        return self.eid

    def getLength(self):
        return self.length


class Net:
    """Every road leads straight to the asked destination: start -> mid -> goal."""

    def getEdge(self, eid):
        return Edge(eid)

    def getShortestPath(self, start, goal, vClass=None):
        return [start, Edge("mid"), goal], 0.0


class Destination(unittest.TestCase):
    def test_gate_1_by_default_and_another_goal_if_given(self):
        length, edges, pos = rg.route_to_gate(Net(), Edge("a"))
        self.assertIn(edges[-1], rg.GATE_EDGES)
        self.assertEqual(length, 200.0 + pos)
        length, edges, pos = rg.route_to_gate(Net(), Edge("a"), {"hospital2": 40.0})
        self.assertEqual((edges, pos, length), (["a", "mid", "hospital2"], 40.0, 240.0))


class Told(unittest.TestCase):
    class Graph:
        def route(self, edge):
            return ["a", "b", "c"], 300.0

    def test_told_from_the_first_normal_road_off_the_route(self):
        df = pd.DataFrame({
            "trip_id": ["hospital_change-s8-amb01"] * 5 + ["detour-s7-amb01"] * 3,
            "road_id": ["a", "b", ":j1", "x", "y", "a", "x", "y"],
            "edge": ["a", "b", "x", "x", "y", "a", "x", "y"]})   # a junction leads into x: not yet off the route
        told = ph.told_rows(self.Graph(), df)
        self.assertEqual(list(told), [False, False, False, True, True, False, False, False])   # detours: never told

    def test_a_trip_that_stays_on_the_route_is_never_told(self):
        df = pd.DataFrame({"trip_id": ["hospital_change-s8-amb02"] * 3, "road_id": ["a", "b", "c"], "edge": ["a", "b", "c"]})
        self.assertFalse(ph.told_rows(self.Graph(), df).any())


if __name__ == "__main__":
    unittest.main()
