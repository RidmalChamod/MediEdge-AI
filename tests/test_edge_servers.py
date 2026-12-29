"""Unit tests for src/mediedge/edge_servers.py (Phase 4 task 2, #94).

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
from mediedge import edge_servers as es  # noqa: E402

CFG = es.load_config()
# four sites in a row, 800 m apart: A and B on E1, C on E2, D on E3
SITES = pd.DataFrame({"site_id": list("ABCD"), "utm_x": [0, 800, 1600, 2400], "utm_y": 0})
MAP = {"A": "E1", "B": "E1", "C": "E2", "D": "E3"}


class Neighbours(unittest.TestCase):
    def test_neighbours_and_areas(self):
        near = es.neighbours(SITES, MAP, 850)
        self.assertEqual(near, {"E1": ["E2"], "E2": ["E1", "E3"], "E3": ["E2"]})
        t = es.areas_between(near).set_index(["from_edge", "to_edge"]).areas
        self.assertEqual((t["E1", "E1"], t["E1", "E2"], t["E1", "E3"], t["E3", "E1"]), (0, 1, 2, 2))

    def test_delay_grows_with_the_areas(self):
        d = es.delay_table(es.neighbours(SITES, MAP, 850), 10).set_index(["from_edge", "to_edge"]).rtt_ms
        self.assertEqual((d["E2", "E2"], d["E2", "E3"], d["E1", "E3"]), (0, 10, 20))

    def test_a_server_without_neighbours_stops(self):
        with self.assertRaises(ValueError):
            es.areas_between(es.neighbours(SITES, MAP, 500))

    def test_the_800_m_table_of_decision_0019(self):
        data = Path(__file__).resolve().parents[1] / "data" / "processed"
        near = es.neighbours(pd.read_csv(data / "towers_uniform_isd800.csv"),
                             es_map(data / "edge_groups_isd800.csv"), CFG["neighbour_m"])
        want = {"E-01": "02 04", "E-02": "01 03 04 05 06 H", "E-03": "02 05", "E-04": "01 02 07 08 H",
                "E-05": "02 03 06 09", "E-06": "02 05 08 09 10 H", "E-07": "04 08", "E-08": "04 06 07 10 H",
                "E-09": "05 06 10", "E-10": "06 08 09", "E-H": "02 04 06 08"}
        self.assertEqual(near, {e: [f"E-{x}" for x in n.split()] for e, n in want.items()})


def es_map(path):
    from mediedge.scoring import load_edge_map
    return load_edge_map(path)


class Load(unittest.TestCase):
    def test_same_seed_same_loads(self):
        a = es.server_state("trip", 1, 100, ["E1", "E2"], CFG)
        pd.testing.assert_frame_equal(a, es.server_state("trip", 1, 100, ["E1", "E2"], CFG))

    def test_loads_do_not_depend_on_other_servers_or_the_length(self):
        long = es.server_state("trip", 1, 100, ["E1", "E2"], CFG)
        short = es.server_state("trip", 1, 40, ["E2"], CFG)
        x = long[(long.edge_id == "E2") & (long.t_trip_s < 40)].load.to_numpy()
        np.testing.assert_array_equal(x, short.load.to_numpy())

    def test_other_trip_repeat_server_or_seed_gives_other_loads(self):
        base = es.server_load("trip", 1, "E1", 50, CFG)[1]
        for args, cfg in ((("trip2", 1, "E1"), CFG), (("trip", 2, "E1"), CFG), (("trip", 1, "E2"), CFG),
                          (("trip", 1, "E1"), {**CFG, "seed": 1})):
            self.assertFalse(np.array_equal(base, es.server_load(*args, 50, cfg)[1]))

    def test_average_spread_and_memory(self):
        cfg = {**CFG, "load_means": [0.5]}
        x = np.array([es.server_load("trip", r, "E1", 121, cfg)[1] for r in range(4000)])
        self.assertAlmostEqual(x.mean(), 0.5, delta=0.01)
        for second in (0, 60, 120):                                   # the same spread from the first second on
            self.assertAlmostEqual(x[:, second].std(), 0.10, delta=0.005)
        self.assertAlmostEqual(np.corrcoef(x[:, 0], x[:, 60])[0, 1], np.exp(-1), delta=0.05)   # memory 60 s

    def test_loads_stay_in_range(self):
        for m in CFG["load_means"]:
            x = np.concatenate([es.server_load("trip", r, "E1", 300, {**CFG, "load_means": [m]})[1] for r in range(50)])
            self.assertGreaterEqual(x.min(), 0)
            self.assertLessEqual(x.max(), CFG["load_max"])

    def test_no_spread_gives_the_average(self):
        mean, x = es.server_load("trip", 1, "E1", 20, {**CFG, "load_std": 0})
        np.testing.assert_allclose(x, mean)


class State(unittest.TestCase):
    def test_down_and_full_servers_cannot_be_chosen(self):
        s = es.server_state("trip", 1, 3, ["E1", "E2"], {**CFG, "load_std": 0, "load_means": [0.5]}, down=["E2"])
        self.assertEqual(list(es.can_be_chosen(s, CFG)), [True, False] * 3)
        full = s.assign(load=CFG["load_max"], up=True)
        self.assertFalse(es.can_be_chosen(full, CFG).any())

    def test_unknown_down_server_stops(self):
        with self.assertRaises(ValueError):
            es.server_state("trip", 1, 3, ["E1"], CFG, down=["E9"])


class Response(unittest.TestCase):
    def test_response_time(self):
        self.assertAlmostEqual(es.response_ms(8, 0.0), 8)
        self.assertAlmostEqual(es.response_ms(8, 0.5, 10), 26)
        self.assertAlmostEqual(es.response_ms(50, 0.5), 100)            # 50 ms AI: the limit is reached at half load
        self.assertAlmostEqual(es.response_p95_ms(8, 0.5, 10), 57.93, places=2)   # 2.996 x 16 + 10


class Config(unittest.TestCase):
    def test_bad_config_stops(self):
        for bad in ({"load_max": 1.0}, {"load_means": [1.2]}, {"load_std": -1}, {"repeats": 0}, {"load_memory_s": 0}):
            with tempfile.TemporaryDirectory() as d:
                p = Path(d) / "c.json"
                p.write_text(json.dumps({**CFG, **bad}), encoding="utf-8")
                with self.assertRaises(ValueError):
                    es.load_config(p)


if __name__ == "__main__":
    unittest.main()
