"""Unit tests for the choice of the weights in scripts/sim/tune_baselines.py (Phase 4 task 5, #106).

    python -m unittest discover tests
"""
import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "sim"))
import tune_baselines as tb  # noqa: E402

COST = {"interruption_s": 10, "over_limit_s": 3, "wasted": 1, "moves": 0.5}


def table(rows):
    """(weights, seed, moves), all other measures 0."""
    return pd.DataFrame([{"method": "b5", "weights": w, "seed": s, "interruption_s": 0, "over_limit_s": 0, "wasted": 0,
                          "moves": m} for w, s, m in rows])


class Choose(unittest.TestCase):
    def test_the_seed_left_out_is_not_used(self):
        # 10 is best on seeds 1 and 2; on seed 3 it is very bad, which only the other two may see
        t = table([("0", 1, 4), ("0", 2, 4), ("0", 3, 4), ("10", 1, 2), ("10", 2, 2), ("10", 3, 90)])
        best = tb.choose(t, COST).set_index("seed_left_out").weights
        self.assertEqual(best.to_dict(), {1: "0", 2: "0", 3: "10"})

    def test_a_tie_takes_the_smaller_weights(self):
        t = table([(w, s, 1) for w in ("10", "5", "40") for s in (1, 2)])
        self.assertEqual(set(tb.choose(t, COST).weights), {"5"})

    def test_names_and_values(self):
        self.assertEqual(tb.values(tb.name((0.05, 0, 0.01))), (0.05, 0, 0.01))
        self.assertEqual(tb.values(""), ())

    def test_one_more_value_only_where_the_largest_was_chosen(self):
        lists = ([0, 0.1], [0, 0.2], [0, 0.3])
        self.assertEqual(tb.longer(lists, pd.Series(["0-0.2-0", "0-0-0"])), ([0, 0.1], [0, 0.2, 0.4], [0, 0.3]))


if __name__ == "__main__":
    unittest.main()
