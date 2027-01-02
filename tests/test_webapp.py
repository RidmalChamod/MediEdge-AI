"""Unit tests for the web app's backend (webapp/backend). A fake clock: no waiting, and a new database for every test.

With Postgres instead of SQLite (the tables of that database are deleted!): set MEDIEDGE_TEST_PG to its address."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["MEDIEDGE_TEST"] = "1"                   # do not create the real database
try:
    from fastapi.testclient import TestClient
except ImportError:
    raise unittest.SkipTest("web app packages not installed: pip install -r webapp/requirements-test.txt")
from webapp.backend import patient  # noqa: E402
from webapp.backend.app import create_app  # noqa: E402
from webapp.backend.replay import Replays  # noqa: E402


class Web(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.time = 1000.0
        self.path = Path(self.dir.name) / "t.sqlite3"
        if os.environ.get("MEDIEDGE_TEST_PG"):
            import psycopg
            self.path = os.environ["MEDIEDGE_TEST_PG"]
            with psycopg.connect(self.path, autocommit=True) as c:
                c.execute("DROP TABLE IF EXISTS questions, notes, alerts, readings, trips, calls, shifts, hospitals, ambulances, staff")
        self.c = TestClient(create_app(self.path, speed=1, now=lambda: self.time))

    def sign_in(self, staff="PM-0417", amb="AMB-12"):
        r = self.c.post("/api/shifts", json={"staff_id": staff, "ambulance_id": amb})
        self.assertEqual(r.status_code, 201)
        return {"X-Token": r.json()["token"]}

    def trip(self, h, **change):
        call = self.c.get("/api/calls/next", headers=h).json()
        r = self.c.post("/api/trips", headers=h, json={"call_id": call["id"], "hospital_id": 1, "severity": "sev2", **change})
        self.assertEqual(r.status_code, 201, r.text)
        return r.json()

    def live(self, h, i):
        return self.c.get(f"/api/trips/{i}/live", headers=h).json()

    def post(self, h, i, what, **body):
        return self.c.post(f"/api/trips/{i}/{what}", headers=h, json=body or None)


class TestCrew(Web):
    def test_whole_journey(self):
        h = self.sign_in()
        x = self.trip(h)
        i, end = x["id"], x["seconds"]
        self.time += 10
        self.assertEqual(self.live(h, i)["t"], 10)
        self.time += end                                    # the warning stops the trip on the way
        x = self.live(h, i)
        self.assertEqual((x["alert"]["kind"], x["alert"]["value"]), ("oxygen", 89))
        self.assertLess(x["t"], end)
        self.time += 50
        self.assertEqual(self.live(h, i)["t"], x["t"])
        self.assertTrue(self.post(h, i, "alert/seen").json()["alert"]["seen_at"])
        self.time += 5
        self.assertEqual(self.live(h, i)["t"], x["t"] + 5)
        self.time += end
        x = self.live(h, i)
        self.assertEqual((x["t"], x["readings"]["oxygen"], x["km_left"]), (end, 95, 0))
        self.assertEqual(self.post(h, i, "notes", text=" Gave aspirin ").status_code, 201)
        self.assertEqual(self.post(h, i, "phone", hospital_id=1, seconds=12).status_code, 201)
        self.assertEqual(self.post(h, i, "send").status_code, 409)      # not arrived yet
        r = self.post(h, i, "arrive").json()
        self.assertEqual([n["text"] for n in r["notes"]], ["Gave aspirin", "Called National Hospital of Sri Lanka (12 s)"])
        self.assertEqual((r["first"]["oxygen"], r["range"]["oxygen_min"], len(r["alerts"])), (96, 89, 1))
        self.assertEqual(self.c.post(f"/api/hospitals/1/patients/{i}/received").status_code, 404)
        self.assertEqual(self.post(h, i, "send").status_code, 200)
        self.assertEqual(self.post(h, i, "notes", text="late").status_code, 409)
        self.assertEqual(self.c.post(f"/api/hospitals/2/patients/{i}/received").status_code, 404)
        self.assertEqual(self.c.post(f"/api/hospitals/1/patients/{i}/received").status_code, 200)
        self.assertTrue(self.live(h, i)["received"])
        s = self.post(h, i, "finish").json()
        replay = self.c.get(f"/api/network/replays/{x['replay_id']}").json()
        self.assertEqual((s["seconds"], s["warnings"], s["stopped_s"]), (end, 1, replay["on"].count(0)))
        self.assertEqual(s["today_s"], replay["others"]["today"].count(0))
        self.assertIsNone(self.c.get("/api/shifts/me", headers=h).json()["trip"])

    def test_parts_of_a_second_are_kept(self):
        h = self.sign_in()
        i = self.trip(h)["id"]
        for _ in range(10):
            self.time += 0.5
            x = self.live(h, i)
        self.assertEqual(x["t"], 5)

    def test_without_the_oxygen_sensor(self):
        h = self.sign_in()
        i = self.trip(h, oxygen_sensor=False)["id"]
        self.time += 1000
        x = self.live(h, i)
        self.assertIsNone(x["readings"]["oxygen"])
        self.assertEqual((x["alert"]["kind"], x["alert"]["value"]), ("heart", 130))

    def test_sign_in_is_needed_and_trips_are_private(self):
        self.assertEqual(self.c.post("/api/shifts", json={"staff_id": "X", "ambulance_id": "AMB-12"}).status_code, 404)
        self.assertEqual(self.c.get("/api/calls/next", headers={"X-Token": "no"}).status_code, 401)
        a, b = self.sign_in(), self.sign_in("PM-0388", "AMB-07")
        i = self.trip(a)["id"]
        self.assertEqual(self.c.get(f"/api/trips/{i}/live", headers=b).status_code, 404)
        self.assertEqual(self.post(b, i, "notes", text="x").status_code, 404)
        self.assertEqual(self.c.delete("/api/shifts/me", headers=a).status_code, 204)
        self.assertEqual(self.c.get(f"/api/trips/{i}/live", headers=a).status_code, 401)

    def test_calls(self):
        h = self.sign_in()
        first = self.c.get("/api/calls/next", headers=h).json()["id"]
        self.assertEqual(self.c.get("/api/calls/next", headers=h).json()["id"], first)
        self.assertEqual(self.c.post(f"/api/calls/{first}/decline", headers=h, json={"reason": "other"}).status_code, 422)
        self.assertEqual(self.c.post(f"/api/calls/{first}/decline", headers=h, json={"reason": "r_far"}).status_code, 204)
        new = self.c.get("/api/calls/next", headers=h).json()["id"]
        self.assertNotEqual(new, first)
        body = {"call_id": new, "hospital_id": 2, "severity": "sev2"}
        self.assertEqual(self.c.post("/api/trips", headers=h, json=body).status_code, 422)      # no simulated route
        self.assertEqual(self.c.post("/api/trips", headers=h, json={**body, "hospital_id": 1, "call_id": first}).status_code, 404)

    def test_empty_and_long_notes(self):
        h = self.sign_in()
        i = self.trip(h)["id"]
        self.assertEqual(self.post(h, i, "notes", text="   ").status_code, 422)
        self.assertEqual(self.post(h, i, "notes", text="x" * 501).status_code, 422)

    def test_saved_after_a_restart(self):
        h = self.sign_in()
        i = self.trip(h)["id"]
        self.post(h, i, "notes", text="kept")
        self.c = TestClient(create_app(self.path, speed=1, now=lambda: self.time))
        self.assertEqual(self.c.get("/api/shifts/me", headers=h).json()["trip"]["id"], i)
        self.assertEqual(self.c.get(f"/api/trips/{i}/report", headers=h).json()["notes"][0]["text"], "kept")


class TestHospitalAndNetwork(Web):
    def test_hospital_sees_notes_only_after_sending(self):
        h = self.sign_in()
        i = self.trip(h)["id"]
        self.post(h, i, "notes", text="private so far")
        p = self.c.get("/api/hospitals/1/patients").json()
        self.assertEqual((len(p), p[0]["notes"], p[0]["ambulance"]), (1, [], "AMB-12"))
        self.assertEqual(self.c.get("/api/hospitals/2/patients").json(), [])
        self.post(h, i, "arrive"), self.post(h, i, "send")
        self.assertEqual(len(self.c.get("/api/hospitals/1/patients").json()[0]["notes"]), 1)

    def test_network_has_no_patient_data(self):
        h = self.sign_in()
        self.trip(h)
        x = self.c.get("/api/network/active").json()
        self.assertEqual(len(x), 1)
        self.assertEqual(set(x[0]), {"id", "replay_id", "t", "seconds", "severity", "ai", "ambulance", "warning"})

    def test_pages_and_data(self):
        self.assertIn("MediEdge AI", self.c.get("/").text)
        for p in ("/api/health", "/api/setup", "/api/network/map", "/api/network/results", "/api/network/replays", "/api/network/agent"):
            self.assertEqual(self.c.get(p).status_code, 200, p)
        self.assertEqual(self.c.get("/api/network/replays/no").status_code, 404)
        r = self.c.get("/no-such-page")
        self.assertEqual((r.status_code, "Page not found" in r.text), (404, True))


class TestData(unittest.TestCase):
    def test_replays_fit_together(self):
        d = Replays()
        self.assertEqual(len(d.results["trips"]), 180)
        for r in d.by_id.values():
            for k in ("xy", "tower", "area", "next", "next_in", "command", "reason", "prep", "prep_state", "ai", "on"):
                self.assertEqual(len(r[k]), r["seconds"], (r["id"], k))
            self.assertEqual(r["command"].count("switch"), sum("moved to" in e["text"] for e in r["events"]))
            self.assertTrue(set(r["area"]) <= set(r["load"]))

    def test_agent_run_fits_its_trip(self):
        r = Replays()
        a, trip = r.agent, r.by_id[r.agent["trip"]]
        for k in ("without", "with"):
            self.assertEqual(len(a["on"][k]), trip["seconds"])
            self.assertEqual(a["on"][k][:a["at"]], trip["on"][:a["at"]])          # the same trip until the message
            self.assertEqual(a["ai"][k][:a["at"]], trip["ai"][:a["at"]])
            self.assertEqual(a["ai"][k][-1], a["new_edge"])
        self.assertEqual(a["ai"]["without"][a["at"]], a["edge"])
        self.assertEqual([a["on"][k][a["at"]:].count(0) for k in ("without", "with")], [31, 1])      # as in docs/data.md
        n = a["all_times"]
        self.assertEqual(n["better"] + n["same"] + n["worse"], n["cases"])

    def test_answers(self):
        for q, a in (("What should I do next?", "ai_a1"), ("Is this a heart attack?", "ai_a2"), ("Which hospital is best?", "ai_a3"),
                     ("මම ඊළඟට කළ යුත්තේ කුමක්ද?", "ai_a1"), ("Give 50 mg morphine?", "ai_a0")):
            self.assertEqual(patient.answer(q), a, q)


if __name__ == "__main__":
    unittest.main()
