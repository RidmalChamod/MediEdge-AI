"""Tests of scripts/agents/notice_demo.py: what happens with the agent's answer. No model and no simulation files needed."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts" / "agents")]
import notice_demo as nd  # noqa: E402
from mediedge.runner import Seen  # noqa: E402


def seen(t, ai="E-05", prep=None, free=None):
    return Seen(t, "E-06", ai, prep, None, float("inf"), 0.0, float("nan"), False, None, {}, free or {}, {})


def answer(*servers):
    return {"servers": [{"edge": e, "status": s, "response_ms": ms} for e, s, ms in servers]}


HEARD = {"wait_s": 1, "stops": ["E-05"],
         "answer": answer(("E-05", "going_down", 20.0), ("E-02", "slow", 280.0), ("E-08", "ok", 40.0))}


class Inner:
    """Stands for B6: stays, and keeps what it was shown."""
    late = False

    def __call__(self, s):
        self.seen = s
        return s.ai_edge


class TestChoose(unittest.TestCase):
    def test_fastest_usable_server(self):
        self.assertEqual(nd.choose(HEARD["answer"], "E-05", seen(0)), "E-08")
        self.assertEqual(nd.choose(HEARD["answer"], "E-05", seen(0, free={"E-08": False})), "E-02")

    def test_none_left(self):
        a = answer(("E-05", "going_down", 20.0), ("E-02", "full", 900.0), ("E-08", "down", None))
        self.assertIsNone(nd.choose(a, "E-05", seen(0)))


class TestWithAgent(unittest.TestCase):
    def agent(self, heard=HEARD):
        return nd.WithAgent(Inner(), 10, "E-05", lambda s: heard)

    def test_moves_only_after_the_answer(self):
        a = self.agent()
        self.assertEqual([a(seen(t)) for t in (9, 10, 11)], ["E-05", "E-05", "E-08"])       # the answer takes 1 s
        self.assertTrue(a.late)
        self.assertEqual(a.active, {11})

    def test_after_the_move_the_method_goes_on_without_that_server(self):
        a = self.agent()
        for t in (10, 11):
            a(seen(t))
        self.assertEqual(a(seen(12, ai="E-08")), "E-08")
        self.assertFalse(a.late)
        self.assertFalse(a.inner.seen.free["E-05"])

    def test_notice_not_understood_changes_nothing(self):
        a = self.agent({**HEARD, "stops": []})
        self.assertEqual([a(seen(t)) for t in (10, 11, 12)], ["E-05"] * 3)
        self.assertEqual(a.active, set())


if __name__ == "__main__":
    unittest.main()
