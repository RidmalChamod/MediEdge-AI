"""Tests for src/mediedge/resource_agent.py (Phase 6 task 3): messages, the rules and the safety check of the answers."""
import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mediedge import resource_agent as ra  # noqa: E402
from mediedge.runner import Seen  # noqa: E402

NEAR = {"E-04": ["E-H"], "E-H": ["E-04", "E-05", "E-08"], "E-08": ["E-H"], "E-05": ["E-H"]}
AREAS = {(a, b): 0 if a == b else 1 if b in NEAR[a] else 2 for a in NEAR for b in NEAR}
LOAD = {"E-04": 0.41, "E-H": 0.90, "E-08": 0.06, "E-05": 0.5}


def msg(ai="E-04", move="E-H", load=None, free=None, up=None):
    load = {**LOAD, **(load or {})}
    free = {**{e: x < 0.99 for e, x in load.items()}, **(free or {})}
    seen = Seen(130, "E-04", ai, None, move, 41.1, 1.0, 59.8, True, None, load, free, {})
    return ra.message("t1", seen, move, NEAR, AREAS, ai_ms=30, rtt_per_area_ms=10, load_max=0.99, limit_ms=100, up=up)


def notice(text="E-08 restarts for maintenance in 120 seconds.", edge="E-08", stops=True, in_s=120):
    return ra.Notice(text, edge, stops, in_s)


def changed(answer, server=None, **change):
    """The answer with fields changed, of one server or of the answer itself."""
    a = copy.deepcopy(answer)
    (a if server is None else a["servers"][server]).update(change)
    return json.dumps(a)


class Message(unittest.TestCase):
    def test_the_three_servers_of_b6(self):
        m = msg()
        self.assertEqual([(s["edge"], s["role"], s["status"]) for s in m["servers"]],
                         [("E-04", "stay", "ok"), ("E-H", "next", "slow"), ("E-08", "neighbour", "ok")])
        self.assertEqual([s["response_ms"] for s in m["servers"]], [60.8, 300.0, 41.9])     # 30 / (1 - load) + 10 per area
        self.assertEqual((m["for_area"], m["t_trip_s"], m["notices"]), ("E-H", 130, []))
        self.assertNotIn("trip_id", ra.model_view(m))

    def test_the_ai_is_already_there(self):
        self.assertEqual([s["role"] for s in msg(ai="E-H")["servers"]], ["stay", "neighbour"])

    def test_full_and_down_servers_are_shown_except_as_neighbour(self):
        m = msg(load={"E-H": 0.99, "E-08": 0.99})
        self.assertEqual([(s["edge"], s["status"]) for s in m["servers"]], [("E-04", "ok"), ("E-H", "full"), ("E-05", "ok")])
        m = msg(free={"E-H": False})
        self.assertEqual((m["servers"][1]["status"], m["servers"][1]["response_ms"], m["servers"][1]["load"]), ("down", None, None))
        m = msg(load={"E-04": 0.99}, free={"E-04": False}, up={"E-04": False})
        self.assertEqual(m["servers"][0]["status"], "down")                 # full and down at the same time: down
        self.assertEqual(ra.reference(m)["alert"], "server_down")


class Notices(unittest.TestCase):
    def test_names_and_numbers(self):
        self.assertTrue(ra.names("Stop of E-08, please wait", "E-08"))
        self.assertFalse(ra.names("E-10 stops", "E-1"))
        self.assertEqual(ra.numbers("E-08 stops in 120 seconds, E-H in 45.5."), {120.0, 45.5})

    def test_the_model_sees_the_text_only(self):
        m = ra.with_notices(msg(), [notice()])
        self.assertEqual(m["notices"], ["E-08 restarts for maintenance in 120 seconds."])

    def test_the_rules_ignore_a_notice_and_the_right_answer_uses_it(self):
        m = ra.with_notices(msg(), [notice()])
        self.assertEqual((ra.reference(m)["servers"][2]["status"], ra.reference(m)["alert"]), ("ok", "none"))
        a = ra.right_answer(m, [notice()])
        self.assertEqual((a["servers"][2]["status"], a["servers"][2]["down_in_s"], a["alert"]), ("going_down", 120, "maintenance"))

    def test_harmless_notice_other_server_and_a_server_that_is_down(self):
        m = msg(free={"E-H": False})
        for n in (notice("E-08 works again.", stops=False, in_s=None), notice("E-01 stops in 5 seconds.", "E-01", in_s=5),
                  notice("E-H stops in 9 seconds.", "E-H", in_s=9)):
            self.assertEqual(ra.right_answer(m, [n]), ra.reference(m))

    def test_the_example_file(self):
        for n in ra.load_notices("E-08"):
            self.assertTrue(ra.names(n.text, "E-08"))
            m = ra.with_notices(msg(), [n])
            self.assertEqual(ra.check(json.dumps(ra.right_answer(m, [n])), m)[1], [], n.text)


class Alert(unittest.TestCase):
    def test_the_most_serious_one(self):
        for have, want in ((["ok", "slow"], "none"), (["ok", "going_down"], "maintenance"),
                           (["ok", "going_down", "down"], "server_down"), (["slow", "down"], "no_good_server")):
            self.assertEqual(ra.alert_of([{"status": s} for s in have]), want)


class Check(unittest.TestCase):
    def setUp(self):
        self.m = ra.with_notices(msg(), [notice()])
        self.right = ra.right_answer(self.m, [notice()])

    def problems(self, text, m=None):
        ans, problems = ra.check(text, m or self.m)
        self.assertEqual(ans is None, bool(problems))
        return problems

    def test_right_answers_pass(self):
        self.assertEqual(self.problems(json.dumps(self.right)), [])
        self.assertEqual(self.problems(json.dumps(ra.reference(msg())), msg()), [])
        self.assertEqual(self.problems("Here it is: " + json.dumps(self.right)), [])

    def test_another_order_is_put_right(self):
        ans, _ = ra.check(json.dumps({**self.right, "servers": self.right["servers"][::-1]}), self.m)
        self.assertEqual([s["edge"] for s in ans["servers"]], ["E-04", "E-H", "E-08"])

    def test_format(self):
        self.assertEqual(self.problems("no idea"), ["not_json"])
        self.assertEqual(self.problems('{"servers": []}'), ["missing:alert", "missing:reason"])
        for bad in ({"servers": "E-04"}, {"servers": [1, 2, 3]}):
            self.assertEqual(self.problems(changed(self.right, **bad)), ["bad:servers"])
        self.assertEqual(self.problems(changed(self.right, 0, status=["ok"])), ["bad:status"])
        self.assertEqual(self.problems(changed(self.right, 0, edge=None)), ["bad:edge"])
        self.assertEqual(self.problems(changed(self.right, 0, response_ms=True)), ["bad:response_ms"])
        self.assertEqual(self.problems(changed(self.right, alert={})), ["bad:alert"])
        self.assertEqual(self.problems(changed(self.right, reason="word " * 21)), ["bad:reason"])

    def test_servers(self):
        s = self.right["servers"]
        for servers in (s[:2], s + [{**s[0], "edge": "E-05"}], [s[0], s[1], s[1]], [s[0], s[1], {**s[2], "edge": "E-05"}]):
            self.assertEqual(self.problems(changed(self.right, servers=servers)), ["wrong_servers"])

    def test_copied_values(self):
        self.assertEqual(self.problems(changed(self.right, 0, response_ms=41.9)), ["changed:response_ms"])
        self.assertEqual(self.problems(changed(self.right, 0, response_ms=None)), ["changed:response_ms"])
        self.assertEqual(self.problems(changed(self.right, 1, status="ok")), ["changed:status"])

    def test_going_down_needs_a_notice_and_its_number(self):
        self.assertEqual(self.problems(changed(self.right, 0, status="going_down", down_in_s=120)),
                         ["no_notice", "bad:down_in_s", "bad:alert"])       # now no server is ok, so the alert is wrong too
        for wrong in (60, 8, None):
            self.assertEqual(self.problems(changed(self.right, 2, down_in_s=wrong)), ["bad:down_in_s"])
        self.assertEqual(self.problems(changed(self.right, 0, down_in_s=120)), ["bad:down_in_s"])
        m = ra.with_notices(msg(free={"E-H": False}), [notice("E-H stops in 9 seconds.", "E-H")])
        self.assertEqual(self.problems(changed(ra.reference(m), 1, status="going_down", down_in_s=9, response_ms=None), m)[0], "no_notice")

    def test_alert(self):
        self.assertEqual(self.problems(changed(self.right, alert="none")), ["bad:alert"])

    def test_a_notice_that_was_not_understood_passes(self):
        self.assertEqual(self.problems(json.dumps(ra.reference(self.m))), [])      # counted in the tests, not here


if __name__ == "__main__":
    unittest.main()
