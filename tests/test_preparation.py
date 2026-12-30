"""Unit tests for src/mediedge/preparation.py (Phase 5 task 3, #112).

    python -m unittest discover tests
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mediedge import preparation as pr  # noqa: E402

CFG = pr.load_config()


class States(unittest.TestCase):
    def test_preparing_ready_used(self):
        p = pr.Preparation("B", 100, 20)
        self.assertEqual([p.update(t) for t in (100, 119, 120, 150)], ["preparing", "preparing", "ready", "ready"])
        p.end("used")
        self.assertEqual(p.update(200), "used")

    def test_fails_by_itself(self):
        p = pr.Preparation("B", 100, 20, fail_after_s=5)
        self.assertEqual([p.update(t) for t in (104, 105, 130)], ["preparing", "failed", "failed"])

    def test_cancelled_or_failed_while_preparing_and_when_ready(self):
        for t in (105, 130):
            for how in ("cancelled", "failed"):
                p = pr.Preparation("B", 100, 20)
                p.update(t)
                p.end(how)
                self.assertEqual(p.update(t + 50), how)

    def test_copy_again(self):
        p = pr.Preparation("B", 0, 10)
        with self.assertRaises(ValueError):
            p.copy_again(5, 2)                                        # not ready yet
        p.update(10)
        p.copy_again(12, 2)
        self.assertEqual([p.update(t) for t in (12, 13, 14)], ["preparing", "preparing", "ready"])

    def test_steps_that_are_not_allowed(self):
        p = pr.Preparation("B", 0, 10)
        for how in ("used", "ready"):                                 # not ready yet; not an end
            with self.assertRaises(ValueError):
                p.end(how)
        p.end("cancelled")
        with self.assertRaises(ValueError):
            p.end("failed")


class Draw(unittest.TestCase):
    def draw(self, trip="x", repeat=1, edge="B", attempt=1, spread=0.2, **cfg):
        return pr.draw(trip, repeat, edge, attempt, 20, spread, CFG | cfg)

    def test_no_spread_is_the_time_of_the_config(self):
        self.assertEqual(self.draw(spread=0), (20, None))

    def test_same_seed_same_result(self):
        self.assertEqual(self.draw(fail_share=0.5), self.draw(fail_share=0.5))
        many = {self.draw(trip=f"t{i}") for i in range(50)}
        self.assertGreater(len(many), 5)
        self.assertNotEqual([self.draw(edge=e, spread=0.5) for e in "ABCDE"],
                            [self.draw(edge=e, spread=0.5, attempt=2) for e in "ABCDE"])

    def test_average_spread_and_failures(self):
        d = [self.draw(trip=f"t{i}", fail_share=0.25) for i in range(4000)]
        work = np.array([w for w, _ in d])
        self.assertAlmostEqual(work.mean(), 20.5, delta=0.3)          # whole seconds, rounded up
        self.assertAlmostEqual(work.std(), 4, delta=0.3)
        self.assertAlmostEqual(np.mean([f is not None for _, f in d]), 0.25, delta=0.03)
        self.assertTrue(all(f is None or 0 <= f < w for w, f in d))

    def test_bad_config(self):
        with tempfile.TemporaryDirectory() as folder:
            f = Path(folder) / "p.json"
            for bad in ({"fail_share": 1.5}, {"max_tries": 0}, {"copy_again_s": 0}):
                f.write_text(json.dumps(CFG | bad))
                with self.assertRaises(ValueError):
                    pr.load_config(f)


if __name__ == "__main__":
    unittest.main()
