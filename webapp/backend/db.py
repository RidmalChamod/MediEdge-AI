"""SQLite database of the web app. One file, nothing to install. Every request uses its own connection and transaction."""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path

SEED = Path(__file__).with_name("seed.json")
SCHEMA = """
CREATE TABLE IF NOT EXISTS staff (id TEXT PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS ambulances (id TEXT PRIMARY KEY, station TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS hospitals (id INTEGER PRIMARY KEY, name TEXT NOT NULL, phone TEXT NOT NULL,
  has_route INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS shifts (id INTEGER PRIMARY KEY, token TEXT UNIQUE NOT NULL, staff_id TEXT NOT NULL REFERENCES staff,
  ambulance_id TEXT NOT NULL REFERENCES ambulances, started_at REAL NOT NULL, ended_at REAL);
CREATE TABLE IF NOT EXISTS calls (id INTEGER PRIMARY KEY, shift_id INTEGER NOT NULL REFERENCES shifts, replay_id TEXT NOT NULL,
  created_at REAL NOT NULL, status TEXT NOT NULL DEFAULT 'open', reason TEXT);
CREATE TABLE IF NOT EXISTS trips (id INTEGER PRIMARY KEY, call_id INTEGER UNIQUE NOT NULL REFERENCES calls,
  shift_id INTEGER NOT NULL REFERENCES shifts, hospital_id INTEGER NOT NULL REFERENCES hospitals, severity TEXT NOT NULL,
  oxygen_sensor INTEGER NOT NULL, status TEXT NOT NULL DEFAULT 'driving', t INTEGER NOT NULL DEFAULT 0,
  clock REAL NOT NULL, started_at REAL NOT NULL, arrived_at REAL, sent_at REAL, received_at REAL, finished_at REAL);
CREATE TABLE IF NOT EXISTS readings (trip_id INTEGER NOT NULL REFERENCES trips, t INTEGER NOT NULL, heart INTEGER NOT NULL,
  oxygen INTEGER, pressure TEXT NOT NULL, breathing INTEGER NOT NULL, PRIMARY KEY (trip_id, t)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS alerts (id INTEGER PRIMARY KEY, trip_id INTEGER NOT NULL REFERENCES trips, t INTEGER NOT NULL,
  kind TEXT NOT NULL, value INTEGER NOT NULL, created_at REAL NOT NULL, seen_at REAL, UNIQUE (trip_id, kind));
CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY, trip_id INTEGER NOT NULL REFERENCES trips, created_at REAL NOT NULL,
  author TEXT NOT NULL, kind TEXT NOT NULL, text TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS questions (id INTEGER PRIMARY KEY, trip_id INTEGER NOT NULL REFERENCES trips, created_at REAL NOT NULL,
  question TEXT NOT NULL, answer TEXT NOT NULL);
"""


class Database:
    def __init__(self, path: Path | str):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        seed = json.loads(SEED.read_text(encoding="utf-8"))
        c = sqlite3.connect(self.path)
        try:
            c.execute("PRAGMA journal_mode=WAL")
            c.executescript(SCHEMA)
            c.executemany("INSERT OR IGNORE INTO staff VALUES (?, ?)", seed["staff"])
            c.executemany("INSERT OR IGNORE INTO ambulances VALUES (?, ?)", seed["ambulances"])
            c.executemany("INSERT OR IGNORE INTO hospitals VALUES (?, ?, ?, ?)", seed["hospitals"])
            c.commit()
        finally:
            c.close()

    @contextmanager
    def tx(self):
        """One transaction: everything is saved, or nothing if there is an error. Writers wait for each other."""
        c = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        c.row_factory = sqlite3.Row
        try:
            c.execute("PRAGMA foreign_keys=ON")
            c.execute("BEGIN IMMEDIATE")
            yield c
            c.execute("COMMIT")
        except BaseException:
            if c.in_transaction:
                c.execute("ROLLBACK")
            raise
        finally:
            c.close()
