"""Unit tests for src/mediedge/a3.py (Phase 2 task 2, #64), on small made-up traces.

The A3 values here are test values, passed in code; they are not the project's values (configs/a3.json, #63).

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
from mediedge.a3 import A3Config, events, load_config, replay_trace  # noqa: E402

NAN = np.nan
CELLS = {"A-1": "A", "A-2": "A", "B-1": "B"}   # two cells on site A, one on site B


def trace(trip="t1", serving=None, **sinr):
    """One trip, one row per second; keyword = cell id with '-' written as '_' (A_1 -> sinr_A-1).
    serving: Simu5G's serving cell in every row (the start cell); None = no serving_cell column."""
    n = len(next(iter(sinr.values())))
    df = pd.DataFrame({"trip_id": trip, "time_s": np.arange(n, dtype=float)})
    if serving is not None:
        df["serving_cell"] = serving
    for k, v in sinr.items():
        df[f"sinr_{k.replace('_', '-')}"] = v
    return df


def cfg(margin=3.0, ttt=1, pp=10.0):
    return A3Config(hysteresis_db=margin, offset_db=0.0, ttt_s=ttt, ping_pong_s=pp)


def run(df, c):
    return replay_trace(df, c, CELLS)


class TestA3(unittest.TestCase):
    def test_handover_after_time_to_trigger(self):
        # B-1 is 5 dB above A-1 from row 2 on; margin 3 dB, ttt 1 s -> condition in rows 2 and 3 -> handover at row 3
        df = trace(A_1=[NAN, 10, 10, 10, 10, 10], A_2=[NAN, 0, 0, 0, 0, 0], B_1=[NAN, 5, 15, 15, 15, 15])
        out = run(df, cfg(margin=3, ttt=1))
        self.assertEqual(out.a3_serving_cell.tolist(), ["", "A-1", "A-1", "B-1", "B-1", "B-1"])
        self.assertEqual(out.a3_handover.tolist(), [0, 0, 0, 1, 0, 0])
        self.assertEqual(out.a3_site_change.tolist(), [0, 0, 0, 1, 0, 0])
        ev = events(out)
        self.assertEqual(len(ev), 1)
        self.assertEqual((ev.time_s[0], ev.from_cell[0], ev.to_cell[0], ev.site_change[0]), (3.0, "A-1", "B-1", 1))

    def test_time_to_trigger_not_reached(self):
        # B-1 is stronger in row 2 only: no handover with ttt 1 s, handover at once with ttt 0
        df = trace(A_1=[NAN, 10, 10, 10, 10], B_1=[NAN, 5, 15, 5, 5])
        self.assertEqual(run(df, cfg(ttt=1)).a3_handover.sum(), 0)
        self.assertEqual(run(df, cfg(ttt=0)).a3_handover.tolist(), [0, 0, 1, 1, 0])   # there and back

    def test_within_margin_no_handover(self):
        # 2 dB and exactly 3 dB above the serving cell: not enough with a 3 dB margin (strictly greater needed)
        for b in (12, 13):
            df = trace(A_1=[NAN, 10, 10, 10, 10], B_1=[NAN, 5, b, b, b])
            self.assertEqual(run(df, cfg(margin=3, ttt=0)).a3_handover.sum(), 0, f"B-1 = {b} dB")

    def test_strongest_of_several_triggered(self):
        # A-2 and B-1 both trigger in row 2; B-1 is stronger
        df = trace(A_1=[NAN, 10, 10], A_2=[NAN, 0, 14], B_1=[NAN, 0, 15])
        self.assertEqual(run(df, cfg(margin=3, ttt=0)).a3_serving_cell.iloc[2], "B-1")

    def test_attach_at_first_beacon_is_not_a_handover(self):
        df = trace(A_1=[NAN, NAN, 5, 5], B_1=[NAN, NAN, 8, 8])
        out = run(df, cfg())
        self.assertEqual(out.a3_serving_cell.tolist(), ["", "", "B-1", "B-1"])
        self.assertEqual(out.a3_handover.sum(), 0)

    def test_start_on_simu5g_cell(self):
        # Simu5G starts on A-1: A3 starts there in row 0 (no beacon yet), so no empty row and no handover at the start
        df = trace(serving="A-1", A_1=[NAN, 10, 10, 10], B_1=[NAN, 8, 8, 8])
        out = run(df, cfg())
        self.assertEqual(out.a3_serving_cell.tolist(), ["A-1"] * 4)
        self.assertEqual(out.a3_serving_site.tolist(), ["A"] * 4)
        self.assertEqual(out.a3_handover.sum(), 0)

    def test_start_on_weaker_cell_needs_a3_to_leave(self):
        # Simu5G starts on A-1, B-1 is stronger at the first beacon: A3 stays on A-1 until B-1 meets margin + ttt
        df = trace(serving="A-1", A_1=[NAN, 10, 10, 10, 10], B_1=[NAN, 12, 15, 15, 15])
        out = run(df, cfg(margin=3, ttt=1))
        self.assertEqual(out.a3_serving_cell.tolist(), ["A-1", "A-1", "A-1", "B-1", "B-1"])
        self.assertEqual(out.a3_handover.tolist(), [0, 0, 0, 1, 0])

    def test_empty_start_cell_falls_back_to_first_beacon(self):
        df = trace(serving=["", "", "B-1", "B-1"], A_1=[NAN, NAN, 5, 5], B_1=[NAN, NAN, 8, 8])
        self.assertEqual(run(df, cfg()).a3_serving_cell.tolist(), ["", "", "B-1", "B-1"])

    def test_unknown_start_cell_stops(self):
        df = trace(serving="Z-1", A_1=[NAN, 10], B_1=[NAN, 5])
        with self.assertRaisesRegex(ValueError, "Z-1"):
            run(df, cfg())

    def test_ping_pong_window(self):
        # A-1 -> B-1 at row 2, back to A-1 at row 3 (1 s later)
        df = trace(A_1=[NAN, 10, 10, 10, 10], B_1=[NAN, 5, 15, 5, 5])
        inside = run(df, cfg(ttt=0, pp=10.0))
        self.assertEqual(inside.a3_ping_pong.tolist(), [0, 0, 1, 1, 0])
        outside = run(df, cfg(ttt=0, pp=0.5))
        self.assertEqual(outside.a3_ping_pong.sum(), 0)

    def test_same_site_is_not_a_site_change(self):
        df = trace(A_1=[NAN, 10, 10, 10], A_2=[NAN, 5, 15, 15])
        out = run(df, cfg(ttt=0))
        self.assertEqual(out.a3_handover.sum(), 1)
        self.assertEqual(out.a3_site_change.sum(), 0)

    def test_trips_are_independent(self):
        # the second trip starts fresh: attach, not a handover from the first trip's last cell
        df = pd.concat([trace("t1", A_1=[NAN, 10, 10], B_1=[NAN, 5, 5]),
                        trace("t2", A_1=[NAN, 5, 5], B_1=[NAN, 10, 10])], ignore_index=True)
        out = run(df, cfg())
        self.assertEqual(out.a3_serving_cell.tolist(), ["", "A-1", "A-1", "", "B-1", "B-1"])
        self.assertEqual(out.a3_handover.sum(), 0)

    def test_unknown_cell_column_stops(self):
        df = trace(A_1=[NAN, 10], Z_1=[NAN, 5])
        with self.assertRaises(ValueError):
            run(df, cfg())


class TestConfig(unittest.TestCase):
    def write(self, values):
        f = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
        json.dump(values, f)
        f.close()
        self.addCleanup(Path(f.name).unlink)
        return f.name

    def test_empty_values_stop(self):
        path = self.write({"_note": "x", "hysteresis_db": None, "offset_db": 0, "ttt_s": 1, "ping_pong_s": 10})
        with self.assertRaisesRegex(ValueError, "hysteresis_db"):
            load_config(path)

    def test_filled_values_load(self):
        path = self.write({"_note": "x", "hysteresis_db": 2, "offset_db": 1, "ttt_s": 1, "ping_pong_s": 10})
        c = load_config(path)
        self.assertEqual((c.margin_db, c.ttt_s, c.ping_pong_s), (3.0, 1, 10.0))

    def test_bad_ttt_stops(self):
        for ttt in (-1, 0.5):
            with self.assertRaises(ValueError):
                A3Config(3.0, 0.0, ttt, 10.0)
        path = self.write({"hysteresis_db": 3, "offset_db": 0, "ttt_s": 0.5, "ping_pong_s": 10})
        with self.assertRaisesRegex(ValueError, "whole number"):
            load_config(path)


if __name__ == "__main__":
    unittest.main()
