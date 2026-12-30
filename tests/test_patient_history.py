"""Unit tests for src/mediedge/patient_history.py (Phase 5 task 4, #113). The switch itself: tests/test_engine.py.

    python -m unittest discover tests
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mediedge.patient_history import Change, History, copy_of, same  # noqa: E402


def history(n=3):
    h = History()
    for i in range(n):
        h.add(f"pulse {90 + i}")
    return h


class Copy(unittest.TestCase):
    def test_copy_then_changes(self):
        old = history()
        new = copy_of(old)
        self.assertTrue(same(old, new))
        self.assertTrue(new.apply(old.add("pulse 95")))
        self.assertEqual((old.number, new.number), (4, 4))
        self.assertTrue(same(old, new))

    def test_old_copy(self):
        old = history()
        new = copy_of(old)
        old.add("pulse 95")                                           # not sent
        self.assertFalse(same(old, new))
        self.assertEqual(new.number, 3)                               # the copy is separate

    def test_after_a_lost_change_the_rest_is_refused(self):
        old = history()
        new = copy_of(old)
        old.add("lost")
        self.assertFalse(new.apply(old.add("next")))
        self.assertFalse(same(old, new))
        self.assertTrue(same(old, copy_of(old)))                      # copying again helps

    def test_damaged_change(self):
        old = history()
        new = copy_of(old)
        sent = old.add("pulse 95")
        self.assertTrue(new.apply(sent._replace(data="pulse 59")))
        self.assertEqual(old.number, new.number)                      # only the checksum shows it
        self.assertFalse(same(old, new))
        new.apply(old.add("pulse 96"))
        self.assertFalse(same(old, new))                              # and it stays visible

    def test_damaged_whole_copy(self):
        old = history()
        broken = History()
        for c in old.changes[:-1] + [Change(3, "pulse 0")]:
            broken.apply(c)
        self.assertFalse(same(old, broken))

    def test_the_same_change_twice_does_no_harm(self):
        old = history()
        new = copy_of(old)
        c = old.add("pulse 95")
        new.apply(c)
        self.assertFalse(new.apply(c))
        self.assertTrue(same(old, new))

    def test_empty(self):
        self.assertTrue(same(History(), copy_of(History())))


if __name__ == "__main__":
    unittest.main()
