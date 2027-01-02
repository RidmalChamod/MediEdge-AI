"""Database of the web app. Every request uses its own connection and transaction.

SQLite (one file, nothing to install) on your own computer. Postgres when DATABASE_URL is set: for hosting that keeps no
files. The SQL is the same for both: written with ? and changed to %s for Postgres, so never write % in a query."""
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
  oxygen INTEGER, pressure TEXT NOT NULL, breathing INTEGER NOT NULL, PRIMARY KEY (trip_id, t));
CREATE TABLE IF NOT EXISTS alerts (id INTEGER PRIMARY KEY, trip_id INTEGER NOT NULL REFERENCES trips, t INTEGER NOT NULL,
  kind TEXT NOT NULL, value INTEGER NOT NULL, created_at REAL NOT NULL, seen_at REAL, UNIQUE (trip_id, kind));
CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY, trip_id INTEGER NOT NULL REFERENCES trips, created_at REAL NOT NULL,
  author TEXT NOT NULL, kind TEXT NOT NULL, text TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS questions (id INTEGER PRIMARY KEY, trip_id INTEGER NOT NULL REFERENCES trips, created_at REAL NOT NULL,
  question TEXT NOT NULL, answer TEXT NOT NULL);
"""


LOCK = 2026                                             # Postgres: one request at a time, as with SQLite


class Postgres:
    """Makes a Postgres connection look like the SQLite one."""

    def __init__(self, url: str):
        import psycopg
        from psycopg.rows import dict_row
        # no prepared statements: they do not work with the connection pooler of Neon
        self.c = psycopg.connect(url, autocommit=True, row_factory=dict_row, prepare_threshold=None, connect_timeout=10)

    def execute(self, sql: str, args=()):
        return self.c.execute(sql.replace("?", "%s"), args or None)

    def executemany(self, sql: str, rows):
        with self.c.cursor() as cur:
            cur.executemany(sql.replace("?", "%s"), rows)

    def close(self):
        self.c.close()


class Database:
    """where: a file (SQLite) or a postgres:// address. Nothing is opened before the first request."""

    def __init__(self, where: Path | str):
        self.url = str(where) if str(where).startswith(("postgres://", "postgresql://")) else None
        self.path = None if self.url else Path(where)
        self.ready = False

    def _connect(self):
        if self.url:
            return Postgres(self.url)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        c = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA journal_mode=WAL")
        c.execute("PRAGMA foreign_keys=ON")
        return c

    def _prepare(self, c) -> None:
        """Tables and sample records, if they are not there yet."""
        schema = SCHEMA
        if self.url:                                    # REAL has too few digits for a time in Postgres
            schema = schema.replace("REAL", "DOUBLE PRECISION").replace("id INTEGER PRIMARY KEY", "id SERIAL PRIMARY KEY")
        for part in filter(str.strip, schema.split(";")):
            c.execute(part)
        seed = json.loads(SEED.read_text(encoding="utf-8"))
        for table, n in (("staff", 2), ("ambulances", 2), ("hospitals", 4)):
            c.executemany(f"INSERT INTO {table} VALUES ({', '.join('?' * n)}) ON CONFLICT DO NOTHING", seed[table])

    @contextmanager
    def tx(self):
        """One transaction: everything is saved, or nothing if there is an error. Requests wait for each other."""
        c = self._connect()
        try:
            c.execute("BEGIN" if self.url else "BEGIN IMMEDIATE")
            try:
                if self.url:
                    c.execute("SELECT pg_advisory_xact_lock(?)", (LOCK,))
                new = not self.ready
                if new:
                    self._prepare(c)
                yield c
                c.execute("COMMIT")
                self.ready = self.ready or new
            except BaseException:
                c.execute("ROLLBACK")
                raise
        finally:
            c.close()
