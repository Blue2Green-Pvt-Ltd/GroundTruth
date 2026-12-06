"""Append-only event store (SQLite). Every observation, finding, model call and action is an event.

Events are never updated or deleted. Anything that must not happen twice (an ingested record, a
sent email) carries a unique key, so replaying after a crash or restart is a no-op.
"""
import json, os, sqlite3, threading, time

_WRITE = threading.RLock()   # the web server answers on worker threads; one writer at a time

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
  seq     INTEGER PRIMARY KEY AUTOINCREMENT,
  at      TEXT NOT NULL,
  type    TEXT NOT NULL,
  key     TEXT UNIQUE,
  source  TEXT,
  payload TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ev_type ON events(type);
"""


class Store:
    def __init__(self, path=None):
        self.path = path or config.DB
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        self.db = sqlite3.connect(self.path, check_same_thread=False)
        self.db.executescript(SCHEMA)

    def append(self, type_, payload, key=None, source=None):
        """Insert an event; returns True if new, False if the key was already recorded."""
        with _WRITE:
            cur = self.db.execute(
                "INSERT OR IGNORE INTO events(at, type, key, source, payload) VALUES (?,?,?,?,?)",
                (time.strftime("%Y-%m-%dT%H:%M:%S"), type_, key, source, json.dumps(payload, ensure_ascii=False)))
            self.db.commit()
        return cur.rowcount == 1

    def has(self, key):
        return self.db.execute("SELECT 1 FROM events WHERE key=?", (key,)).fetchone() is not None

    def all(self, type_=None):
        q = "SELECT seq, at, type, key, source, payload FROM events"
        rows = self.db.execute(q + (" WHERE type=? ORDER BY seq" if type_ else " ORDER BY seq"),
                               (type_,) if type_ else ()).fetchall()
        return [{"seq": s, "at": a, "type": t, "key": k, "source": src, **json.loads(p)} for s, a, t, k, src, p in rows]

    def observations(self):
        return self.all("observation")
