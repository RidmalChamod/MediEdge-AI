"""MediEdge AI web app: REST API and web pages (SparkX Submission 4).

    python -m uvicorn webapp.backend.app:app --port 8000        # from the repo folder, then http://127.0.0.1:8000
    http://127.0.0.1:8000/docs                                  # every address of the API, with a try-out button

Settings (environment variables): DATABASE_URL = Postgres (hosted app), or else MEDIEDGE_DB = database file, MEDIEDGE_SPEED = simulated seconds per real second.

Everything about the patient is sample data (patient.py). Everything about towers, servers and the AI's place comes from
recorded simulation trips (replay.py). A trip moves on when somebody asks for it: the server works out how many seconds
have passed since the last time. It stands still while a warning is open.
"""
from __future__ import annotations

import os
import secrets
import time
from pathlib import Path
from typing import Annotated, Callable, Literal

from fastapi import FastAPI, Header, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, StringConstraints

from . import patient
from .db import Database
from .replay import Replays

HERE = Path(__file__).resolve().parent
FRONTEND = HERE.parent / "frontend"
CREW_REPLAY = "peak-s5-amb14"                      # starts in the east (Borella), like the sample call
Token = Annotated[str, Header(alias="X-Token")]
SHOW_S = 12 * 3600                                  # the hospital sees the trips of the last 12 hours
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class ShiftIn(BaseModel):
    staff_id: str
    ambulance_id: str


class DeclineIn(BaseModel):
    reason: Literal["r_busy", "r_car", "r_far"]


class TripIn(BaseModel):
    call_id: int
    hospital_id: int
    severity: Literal["sev1", "sev2", "sev3", "sev4"]
    oxygen_sensor: bool = True


class NoteIn(BaseModel):
    text: Text


class PhoneIn(BaseModel):
    hospital_id: int
    seconds: Annotated[int, "length of the call"] = 0


def create_app(db_path: Path | str | None = None, speed: float | None = None, now: Callable[[], float] = time.time) -> FastAPI:
    """now: the clock, so that tests do not have to wait."""
    db = Database(db_path or os.environ.get("DATABASE_URL") or os.environ.get("MEDIEDGE_DB") or HERE / "var" / "mediedge.sqlite3")
    speed = speed or float(os.environ.get("MEDIEDGE_SPEED") or 2.5)
    replays = Replays()
    app = FastAPI(title="MediEdge AI", version="1.0", description="Sample patients, recorded simulation trips. Not for medical use.")

    # --- helpers -----------------------------------------------------------------------------------------------
    def one(c, sql: str, *args):
        return c.execute(sql, args).fetchone()

    def shift_of(c, token: str):
        s = one(c, "SELECT s.*, p.name FROM shifts s JOIN staff p ON p.id = s.staff_id WHERE token = ? AND ended_at IS NULL", token)
        if not s:
            raise HTTPException(401, "Start work first")
        return s

    def length(replay_id: str) -> int:
        return replays.by_id[replay_id]["seconds"] - 1

    def advance(c, trip_id: int):
        """Move the trip on to now, second by second: readings and warnings. Returns the trip with its replay."""
        q = "SELECT t.*, c.replay_id FROM trips t JOIN calls c ON c.id = t.call_id WHERE t.id = ?"
        trip = one(c, q, trip_id)
        if trip["status"] != "driving":
            return trip
        end, t, clock = length(trip["replay_id"]), trip["t"], now()
        alert = one(c, "SELECT * FROM alerts WHERE trip_id = ?", trip_id)
        if alert and not alert["seen_at"]:
            c.execute("UPDATE trips SET clock = ? WHERE id = ?", (clock, trip_id))
            return one(c, q, trip_id)
        steps = max(0, int((clock - trip["clock"]) * speed))
        r = dict(one(c, "SELECT heart, oxygen, pressure, breathing FROM readings WHERE trip_id = ? AND t = ?", trip_id, t))
        used, rows = 0, []
        for _ in range(min(steps, end - t)):
            t, used = t + 1, used + 1
            r = patient.next_reading(r, t, end, bool(trip["oxygen_sensor"]), bool(alert))
            rows.append((trip_id, t, r["heart"], r["oxygen"], r["pressure"], r["breathing"]))
            w = None if alert else patient.warning(r)
            if w:
                c.execute("INSERT INTO alerts (trip_id, t, kind, value, created_at) VALUES (?, ?, ?, ?, ?)", (trip_id, t, *w, clock))
                break
        if rows:
            c.executemany("INSERT INTO readings VALUES (?, ?, ?, ?, ?, ?)", rows)
        # keep the part of a second that was not used yet, unless the trip stands still now
        left = trip["clock"] + used / speed if used == steps else clock
        c.execute("UPDATE trips SET t = ?, clock = ? WHERE id = ?", (t, left, trip_id))
        return one(c, q, trip_id)

    def own_trip(c, trip_id: int, token: str, *status: str):
        """The trip of this crew, moved on to now. status: only allowed in these."""
        s = shift_of(c, token)
        if not one(c, "SELECT 1 FROM trips WHERE id = ? AND shift_id = ?", trip_id, s["id"]):
            raise HTTPException(404, "No such trip")
        trip = advance(c, trip_id)
        if status and trip["status"] not in status:
            raise HTTPException(409, f"Not possible now: the trip is {trip['status']}")
        return s, trip

    def add_note(c, trip_id: int, author: str, kind: str, text: str):
        c.execute("INSERT INTO notes (trip_id, created_at, author, kind, text) VALUES (?, ?, ?, ?, ?)", (trip_id, now(), author, kind, text))

    def live(c, trip) -> dict:
        end = length(trip["replay_id"])
        km = replays.by_id[trip["replay_id"]]["km"]
        alert = one(c, "SELECT id, t, kind, value, seen_at FROM alerts WHERE trip_id = ?", trip["id"])
        return {"id": trip["id"], "status": trip["status"], "severity": trip["severity"], "hospital_id": trip["hospital_id"],
                "oxygen_sensor": bool(trip["oxygen_sensor"]), "replay_id": trip["replay_id"], "t": trip["t"], "seconds": end,
                "km_left": round(km * (1 - trip["t"] / end), 1), "received": trip["received_at"] is not None,
                "readings": dict(one(c, "SELECT heart, oxygen, pressure, breathing FROM readings WHERE trip_id = ? AND t = ?", trip["id"], trip["t"])),
                "alert": dict(alert) if alert else None, "ai": replays.ai(trip["replay_id"], trip["t"])}

    def report(c, trip) -> dict:
        s = one(c, """SELECT MIN(heart) heart_min, MAX(heart) heart_max, MIN(oxygen) oxygen_min, MAX(oxygen) oxygen_max
                      FROM readings WHERE trip_id = ?""", trip["id"])
        first = one(c, "SELECT heart, oxygen FROM readings WHERE trip_id = ? ORDER BY t LIMIT 1", trip["id"])
        who = one(c, """SELECT p.name paramedic, s.ambulance_id ambulance FROM shifts s JOIN staff p ON p.id = s.staff_id
                        WHERE s.id = ?""", trip["shift_id"])
        return {**live(c, trip), **dict(who), "range": dict(s), "first": dict(first), "sent_at": trip["sent_at"],
                "received_at": trip["received_at"],
                "alerts": [dict(x) for x in c.execute("SELECT kind, value, t, created_at, seen_at FROM alerts WHERE trip_id = ?", (trip["id"],))],
                "notes": [dict(x) for x in c.execute("SELECT created_at, author, kind, text FROM notes WHERE trip_id = ? ORDER BY id", (trip["id"],))]}

    def active(c, where: str, *args) -> list:
        """Trips of crews that are still at work, moved on to now."""
        ids = [x["id"] for x in c.execute(f"SELECT t.id FROM trips t JOIN shifts s ON s.id = t.shift_id WHERE {where} ORDER BY t.id DESC LIMIT 10", args)]
        return [advance(c, i) for i in ids]

    # --- start -------------------------------------------------------------------------------------------------
    @app.get("/api/health", tags=["system"])
    def health():
        with db.tx() as c:
            return {"ok": True, "trips": one(c, "SELECT COUNT(*) n FROM trips")["n"], "replays": len(replays.by_id)}

    @app.get("/api/setup", tags=["system"])
    def setup():
        """Lists for the start screens."""
        with db.tx() as c:
            return {"staff": [dict(x) for x in c.execute("SELECT id, name FROM staff")],
                    "ambulances": [{"id": x["station"], "name": x["id"]} for x in c.execute("SELECT * FROM ambulances")],
                    "hospitals": [{**dict(x), "has_route": bool(x["has_route"])} for x in c.execute("SELECT * FROM hospitals ORDER BY id")]}

    # --- crew --------------------------------------------------------------------------------------------------
    @app.post("/api/shifts", status_code=201, tags=["crew"])
    def start_work(b: ShiftIn):
        """Sign in. No password: these are sample people (see webapp/README.md before real use)."""
        with db.tx() as c:
            p = one(c, "SELECT * FROM staff WHERE id = ?", b.staff_id)
            a = one(c, "SELECT * FROM ambulances WHERE id = ?", b.ambulance_id)
            if not p or not a:
                raise HTTPException(404, "Unknown name or ambulance")
            token = secrets.token_urlsafe(24)
            c.execute("INSERT INTO shifts (token, staff_id, ambulance_id, started_at) VALUES (?, ?, ?, ?)", (token, p["id"], a["id"], now()))
            return {"token": token}

    @app.get("/api/shifts/me", tags=["crew"])
    def my_shift(token: Token):
        """Who is signed in, and the trip that is not finished (after the page was loaded again)."""
        with db.tx() as c:
            s = shift_of(c, token)
            a = one(c, "SELECT * FROM ambulances WHERE id = ?", s["ambulance_id"])
            trip = one(c, "SELECT id FROM trips WHERE shift_id = ? AND status != 'finished'", s["id"])
            return {"staff": {"id": s["staff_id"], "name": s["name"]}, "ambulance": {"id": a["station"], "name": a["id"]},
                    "trip": live(c, advance(c, trip["id"])) if trip else None}

    @app.delete("/api/shifts/me", status_code=204, tags=["crew"])
    def stop_work(token: Token):
        with db.tx() as c:
            c.execute("UPDATE shifts SET ended_at = ? WHERE id = ?", (now(), shift_of(c, token)["id"]))

    @app.get("/api/calls/next", tags=["crew"])
    def next_call(token: Token):
        """The open emergency call of this crew. The call is always the same sample call."""
        with db.tx() as c:
            s = shift_of(c, token)
            call = one(c, "SELECT * FROM calls WHERE shift_id = ? AND status = 'open'", s["id"])
            if not call:
                call = one(c, "INSERT INTO calls (shift_id, replay_id, created_at) VALUES (?, ?, ?) RETURNING *", s["id"], CREW_REPLAY, now())
            r = replays.by_id[call["replay_id"]]
            return {"id": call["id"], "created_at": call["created_at"], "km": r["km"], "seconds": r["seconds"], "replay_id": r["id"]}

    @app.post("/api/calls/{call_id}/decline", status_code=204, tags=["crew"])
    def decline(call_id: int, b: DeclineIn, token: Token):
        with db.tx() as c:
            s = shift_of(c, token)
            n = c.execute("UPDATE calls SET status = 'declined', reason = ? WHERE id = ? AND shift_id = ? AND status = 'open'",
                          (b.reason, call_id, s["id"])).rowcount
            if not n:
                raise HTTPException(404, "No such open call")

    @app.post("/api/trips", status_code=201, tags=["crew"])
    def start_care(b: TripIn, token: Token):
        with db.tx() as c:
            s = shift_of(c, token)
            call = one(c, "SELECT * FROM calls WHERE id = ? AND shift_id = ? AND status = 'open'", b.call_id, s["id"])
            if not call:
                raise HTTPException(404, "No such open call")
            h = one(c, "SELECT * FROM hospitals WHERE id = ?", b.hospital_id)
            if not h or not h["has_route"]:
                raise HTTPException(422, "There is no simulated route to this hospital")
            c.execute("UPDATE calls SET status = 'accepted' WHERE id = ?", (call["id"],))
            i = one(c, "INSERT INTO trips (call_id, shift_id, hospital_id, severity, oxygen_sensor, clock, started_at) VALUES (?, ?, ?, ?, ?, ?, ?) RETURNING id",
                    call["id"], s["id"], h["id"], b.severity, int(b.oxygen_sensor), now(), now())["id"]
            r = patient.START
            c.execute("INSERT INTO readings VALUES (?, 0, ?, ?, ?, ?)",
                      (i, r["heart"], r["oxygen"] if b.oxygen_sensor else None, r["pressure"], r["breathing"]))
            return live(c, advance(c, i))

    @app.get("/api/trips/{trip_id}/live", tags=["crew"])
    def trip_live(trip_id: int, token: Token):
        with db.tx() as c:
            return live(c, own_trip(c, trip_id, token)[1])

    @app.post("/api/trips/{trip_id}/alert/seen", tags=["crew"])
    def alert_seen(trip_id: int, token: Token):
        """The crew has seen the warning. The trip goes on and the patient gets better."""
        with db.tx() as c:
            _, trip = own_trip(c, trip_id, token)
            c.execute("UPDATE alerts SET seen_at = ? WHERE trip_id = ? AND seen_at IS NULL", (now(), trip_id))
            return live(c, trip)

    @app.post("/api/trips/{trip_id}/notes", status_code=201, tags=["crew"])
    def note(trip_id: int, b: NoteIn, token: Token):
        with db.tx() as c:
            s, _ = own_trip(c, trip_id, token, "driving", "arrived")       # a sent report does not change
            add_note(c, trip_id, s["name"], "note", b.text)
            return {"ok": True}

    @app.post("/api/trips/{trip_id}/phone", status_code=201, tags=["crew"])
    def phone(trip_id: int, b: PhoneIn, token: Token):
        """Save a phone call as a note. Nobody is really called."""
        with db.tx() as c:
            s, _ = own_trip(c, trip_id, token, "driving", "arrived")
            h = one(c, "SELECT * FROM hospitals WHERE id = ?", b.hospital_id)
            if not h:
                raise HTTPException(404, "No such hospital")
            add_note(c, trip_id, s["name"], "phone", f"Called {h['name'].split(' · ')[0]} ({max(1, b.seconds)} s)")
            return {"ok": True}

    @app.post("/api/trips/{trip_id}/questions", tags=["crew"])
    def question(trip_id: int, b: NoteIn, token: Token):
        """Ask the AI helper. Returns the key of a fixed answer and the readings of now."""
        with db.tx() as c:
            _, trip = own_trip(c, trip_id, token)
            key = patient.answer(b.text)
            c.execute("INSERT INTO questions (trip_id, created_at, question, answer) VALUES (?, ?, ?, ?)", (trip_id, now(), b.text, key))
            x = live(c, trip)
            return {"answer": key, "readings": x["readings"], "minutes": max(1, round((x["seconds"] - x["t"]) / 60))}

    @app.post("/api/trips/{trip_id}/arrive", tags=["crew"])
    def arrive(trip_id: int, token: Token):
        with db.tx() as c:
            own_trip(c, trip_id, token, "driving", "arrived")
            c.execute("UPDATE trips SET status = 'arrived', arrived_at = COALESCE(arrived_at, ?) WHERE id = ?", (now(), trip_id))
            return report(c, advance(c, trip_id))

    @app.get("/api/trips/{trip_id}/report", tags=["crew"])
    def trip_report(trip_id: int, token: Token):
        with db.tx() as c:
            return report(c, own_trip(c, trip_id, token)[1])

    @app.post("/api/trips/{trip_id}/send", tags=["crew"])
    def send(trip_id: int, token: Token):
        with db.tx() as c:
            own_trip(c, trip_id, token, "arrived")
            c.execute("UPDATE trips SET status = 'sent', sent_at = ? WHERE id = ?", (now(), trip_id))
            return report(c, advance(c, trip_id))

    @app.post("/api/trips/{trip_id}/finish", tags=["crew"])
    def finish(trip_id: int, token: Token):
        with db.tx() as c:
            _, trip = own_trip(c, trip_id, token, "sent")
            c.execute("UPDATE trips SET status = 'finished', finished_at = ? WHERE id = ?", (now(), trip_id))
            stop = replays.stopped(trip["replay_id"], trip["t"])
            return {"seconds": trip["t"], "warnings": one(c, "SELECT COUNT(*) n FROM alerts WHERE trip_id = ?", trip_id)["n"],
                    "stopped_s": stop, "today_s": replays.stopped_today(trip["replay_id"], trip["t"]), "available": round(100 * (1 - stop / (trip["t"] + 1)), 1)}

    # --- hospital ----------------------------------------------------------------------------------------------
    @app.get("/api/hospitals/{hospital_id}/patients", tags=["hospital"])
    def patients(hospital_id: int):
        """Patients on the way, and reports. Crew notes are shown after the report was sent."""
        with db.tx() as c:
            out = []
            for trip in active(c, "t.hospital_id = ? AND t.started_at > ? AND (s.ended_at IS NULL OR t.sent_at IS NOT NULL)",
                               hospital_id, now() - SHOW_S):
                x = report(c, trip)
                if not trip["sent_at"]:
                    x["notes"] = []
                out.append(x)
            return out

    @app.post("/api/hospitals/{hospital_id}/patients/{trip_id}/received", tags=["hospital"])
    def received(hospital_id: int, trip_id: int):
        with db.tx() as c:
            n = c.execute("UPDATE trips SET received_at = COALESCE(received_at, ?) WHERE id = ? AND hospital_id = ? AND sent_at IS NOT NULL",
                          (now(), trip_id, hospital_id)).rowcount
            if not n:
                raise HTTPException(404, "No report to confirm")
            return {"ok": True}

    # --- network -----------------------------------------------------------------------------------------------
    @app.get("/api/network/map", tags=["network"])
    def network_map():
        return replays.map

    @app.get("/api/network/results", tags=["network"])
    def network_results():
        """All 180 simulated trips, three methods."""
        return replays.results

    @app.get("/api/network/agent", tags=["network"])
    def network_agent():
        """One recorded run with and without the Resource Agent."""
        return replays.agent

    @app.get("/api/network/replays", tags=["network"])
    def network_replays():
        return replays.short()

    @app.get("/api/network/replays/{replay_id}", tags=["network"])
    def network_replay(replay_id: str):
        if replay_id not in replays.by_id:
            raise HTTPException(404, "No such trip")
        return replays.by_id[replay_id]

    @app.get("/api/network/active", tags=["network"])
    def network_active():
        """Ambulances that are driving now. No patient data except how serious it is."""
        with db.tx() as c:
            out = []
            for trip in active(c, "t.status = 'driving' AND s.ended_at IS NULL"):
                x = live(c, trip)
                if x["t"] >= x["seconds"]:
                    continue                                       # at the hospital
                amb = one(c, "SELECT ambulance_id FROM shifts WHERE id = ?", trip["shift_id"])["ambulance_id"]
                out.append({k: x[k] for k in ("id", "replay_id", "t", "seconds", "severity", "ai")} | {
                    "ambulance": amb, "warning": bool(x["alert"] and not x["alert"]["seen_at"])})
            return out

    app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="frontend")
    return app


app = create_app() if os.environ.get("MEDIEDGE_TEST") != "1" else None
