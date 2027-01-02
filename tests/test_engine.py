"""Unit tests for src/mediedge/engine.py in the test runner (Phase 5 tasks 4-6, #113-#115), on small made-up trips.

    python -m unittest discover tests
"""
import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mediedge import engine as en, runner  # noqa: E402
from mediedge.runner import Rules, always_move, totals  # noqa: E402
from test_runner import at, servers, trip  # noqa: E402

SETUP = en.Setup(near={"A": ["B", "C"], "B": ["A", "C"], "C": ["A", "B"]},
                 areas={(a, b): int(a != b) for a in "ABC" for b in "ABC"}, limit_ms=100,
                 trigger={"margin_s": 10, "sure": 0.95, "prep_spread": 0.0, "horizon_s": 60, "min_prob": 0.6},
                 preparation={"seed": 1, "fail_share": 0.0, "max_tries": 2, "copy_again_s": 1},
                 safety={"limit_rule": True, "ai_ms": 30, "rtt_per_area_ms": 10, "need_gpu_gb": None})
AB = trip(("A", 60), ("B", 40))


def play(tr=AB, choose=always_move, rules=Rules(20), state=None, setup=SETUP, damage=()):
    e = en.Engine("x", 1, tr.cur_edge.iat[0], rules, setup, damage)
    return runner.play(tr, choose, rules, state, engine=e)


def commands(log):
    return [(int(t), c, r) for t, c, r in zip(log.t_trip_s, log.command, log.reason) if c != "wait"]


class Timing(unittest.TestCase):
    def test_waits_then_starts_and_switches(self):
        log = play()                                                  # start at 20 + 10 s before the move
        self.assertEqual(commands(log), [(30, "start", "in_time_window"), (60, "switch", "")])
        self.assertEqual(set(log.reason[:30]), {"too_early"})
        self.assertEqual((totals(log)["interruption_s"], en.totals(log)["idle_ready_s"]), (0, 10))

    def test_missed_move_starts_at_once(self):
        log = play(trip(("A", 30), ("B", 40), nxt={t: None for t in range(30)}))
        self.assertEqual(commands(log), [(30, "start", "already_there"), (50, "switch", "")])

    def test_at_once_is_the_simple_step(self):
        full = {("B", t) for t in range(5, 25)} | {("C", 70)}
        trips = [AB, trip(("A", 40), ("B", 30), ("A", 15), ("C", 40)),
                 trip(("A", 30), ("B", 40), ("C", 30), nxt={**{t: "C" for t in range(10, 17)}, 25: None, 26: None})]
        setup = SETUP._replace(at_once=True, safety=SETUP.safety | {"limit_rule": False})
        for tr in trips:
            for case in runner.CASES:
                for state in (None, servers(len(tr), full=full, down={("C", t) for t in range(12, 15)})):
                    rules = Rules(20, switch_s=1, case=case)
                    a, b = runner.play(tr, always_move, rules, state), play(tr, rules=rules, state=state, setup=setup)
                    a.loc[a.reason.eq("target_down") & a.command.eq("cancel"), "prep_state"] = "failed"    # only in the engine
                    pd.testing.assert_frame_equal(a.drop(columns=["reason", "fallback"]),
                                                  b.drop(columns=["reason", "fallback"]))


class Safety(unittest.TestCase):
    def test_rejected_plan_stays_and_is_counted_once(self):
        state = servers(100)
        state.loc[state.edge_id == "B", "load"] = 0.9                 # 300 ms; A: 60 + 10 ms
        log = play(state=state)
        self.assertEqual((commands(log), set(log.ai_edge)), ([], {"A"}))
        self.assertEqual(set(log.fallback[30:]), {"stay"})
        self.assertEqual(en.totals(log)["rejected_over_limit"], 1)

    def test_rejected_by_the_limit_is_a_decision_to_stay(self):
        state = servers(100)
        state.loc[state.edge_id == "B", "load"] = 0.9
        self.assertTrue(play(state=state, rules=Rules(20, case="stops")).running.all())

    def test_target_goes_down_during_the_preparation(self):
        log = play(state=servers(100, down={("B", t) for t in range(40, 100)}))
        self.assertEqual(commands(log), [(30, "start", "in_time_window"), (40, "cancel", "target_down")])
        self.assertEqual((log.prep_state[40], log.reason[41], log.fallback[41]), ("failed", "target_down", "stay"))
        self.assertTrue(log.running.all())                            # the AI keeps running on A


class OwnServerFails(unittest.TestCase):
    def down(self, second, edge="A", n=100):
        return servers(n, down={(edge, t) for t in range(second, n)})

    def test_uses_the_server_being_prepared_as_soon_as_it_is_ready(self):
        log = play(state=self.down(40))                               # B is ready at 50, the ambulance arrives at 60
        self.assertEqual(commands(log)[1:], [(50, "switch", "backup_own_copy")])
        self.assertEqual(list(log.t_trip_s[~log.running]), list(range(40, 50)))
        self.assertEqual(set(log.fallback[40:51]), {"prepared"})

    def test_ready_server_with_the_history(self):
        log = play(state=self.down(55), rules=Rules(20, switch_s=2))
        self.assertEqual(commands(log)[1:], [(55, "switch", "backup")])
        self.assertEqual(list(log.t_trip_s[~log.running]), [55, 56])

    def test_damaged_copy_is_replaced_by_the_ambulance_s_own(self):
        e = en.Engine("x", 1, "A", Rules(20), SETUP, damage=[52])     # ready at 50, so the copy is damaged when A fails
        log = runner.play(AB, always_move, Rules(20), self.down(55), engine=e)
        self.assertEqual(commands(log)[1:], [(55, "switch", "backup_own_copy")])
        self.assertEqual([c.data for c in e.old.changes],             # nothing lost; no change in the second A fails
                         [f"second {t}" for t in range(100) if t != 55])

    def test_nothing_prepared_takes_the_chosen_server(self):
        log = play(state=self.down(5))                                # does not wait for the trigger
        self.assertEqual(commands(log), [(5, "start", "current_down"), (25, "switch", "backup_own_copy")])
        self.assertEqual((log.fallback[5], log.ai_edge[25]), ("plan", "B"))
        self.assertEqual(en.totals(log)["own_copy"], 1)

    def test_nothing_chosen_takes_the_neighbour_with_the_lowest_load(self):
        state = self.down(5)
        state.loc[state.edge_id == "C", "load"] = 0.2
        log = play(choose=lambda s: s.ai_edge, state=state)           # never move
        self.assertEqual((log.fallback[5], log.ai_edge[25]), ("neighbour", "C"))

    def test_the_backup_fails_too(self):
        n = 100
        state = servers(n, down={("A", t) for t in range(5, n)} | {("B", t) for t in range(15, n)})
        log = play(choose=lambda s: "B" if s.t < 20 and s.ai_edge == "A" else None, state=state)
        self.assertEqual([c[:2] for c in commands(log)], [(5, "start"), (15, "cancel"), (16, "start"), (36, "switch")])
        self.assertEqual(log.ai_edge[36], "C")

    def test_no_server_left(self):
        state = servers(100, down={(e, t) for e in "ABC" for t in range(5, 100)})
        log = play(state=state)
        self.assertEqual((commands(log), int((~log.running).sum())), ([], 95))


class History(unittest.TestCase):
    def test_no_switch_with_a_damaged_copy(self):
        log = play(damage=[55])                                       # ready at 50; checked at 60, copied again
        self.assertEqual((log.reason[60], commands(log)[1:]), ("history_differs", [(61, "switch", "")]))
        self.assertTrue(log.running.all())

    def test_damage_before_the_copy_does_not_matter(self):
        self.assertEqual(at(play(damage=[45]), "switch"), [60])


class FailedPreparation(unittest.TestCase):
    def setup_fail(self, tries):
        return SETUP._replace(preparation=SETUP.preparation | {"fail_share": 1.0, "max_tries": tries})

    def test_no_time_left_stays_until_the_next_area(self):
        exact = SETUP.trigger | {"margin_s": 0}                       # start at 30 for 30 s: no time for a second try
        log = play(setup=self.setup_fail(2)._replace(trigger=exact), rules=Rules(30))
        (start, *_), (fail, *why) = commands(log)[:2]
        self.assertEqual((start, why), (30, ["cancel", "prep_failed"]))
        self.assertEqual(set(log.reason[fail + 1:60]), {"prep_failed"})
        self.assertEqual(log.command[60], "start")                    # in B: tried again

    def test_tries(self):
        early = SETUP.trigger | {"margin_s": 60}                      # starts at once, so there is time to try again
        n = [len([t for t in at(play(setup=self.setup_fail(k)._replace(trigger=early), rules=Rules(5)), "start")
                  if t < 50]) for k in (1, 2, 3)]
        self.assertEqual(n, [1, 2, 3])
        log = play(setup=self.setup_fail(1), rules=Rules(5))
        self.assertTrue(log.running.all())


if __name__ == "__main__":
    unittest.main()
