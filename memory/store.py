"""Scenario-specific event ledger, lesson versions and sparse concept vectors."""

import json
import math
import re
import sqlite3
from collections import Counter
from datetime import datetime, timedelta, timezone

from guardrails.policy import RULES, require

GROUPS = [
    "id identifier length width characters capacity receiver field limit",
    "patch finding evidence proof coverage verified asset assets affected verification",
    "recovery interval healthy minutes health uptime sustained duration",
]
CONCEPT = {w: str(i) for i, g in enumerate(GROUPS) for w in g.split()}


def vector(text):
    return Counter(
        CONCEPT.get(w, w)
        for w in re.findall(r"[a-z0-9]+", text.lower())
        if len(w) > 1 and w not in ("and", "the", "of", "to", "for", "with", "in")
    )


def similarity(a, b):
    x, y = vector(a), vector(b)
    dot = sum(x[k] * y[k] for k in x)
    norm = math.sqrt(sum(n * n for n in x.values()) * sum(n * n for n in y.values()))
    return round(dot / norm, 4) if norm else 0


def now(days=0):
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat(
        timespec="seconds"
    )


class Store:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS events(
        seq INTEGER PRIMARY KEY,scope TEXT,stamp TEXT,run TEXT,kind TEXT,detail TEXT,extra TEXT);
        CREATE INDEX IF NOT EXISTS event_scope ON events(scope,seq);
        CREATE TABLE IF NOT EXISTS lessons(
        id INTEGER PRIMARY KEY,scope TEXT,source TEXT,stamp TEXT,body TEXT,confidence INTEGER,
        status TEXT,expires TEXT,origin TEXT,revision INTEGER);
        """)

    def log(self, scope, run, kind, detail, **extra):
        self.db.execute(
            "INSERT INTO events VALUES(NULL,?,?,?,?,?,?)",
            (scope, now(), run, kind, detail, json.dumps(extra)),
        )

    def events(self, scope):
        return [
            dict(row, extra=json.loads(row["extra"]))
            for row in self.db.execute(
                "SELECT * FROM events WHERE scope=? ORDER BY seq DESC", (scope,)
            )
        ]

    def lessons(self, scope, query):
        rows = []
        for r in self.db.execute(
            "SELECT * FROM lessons WHERE scope=? ORDER BY id DESC", (scope,)
        ):
            row = dict(r)
            if row["status"] == "approved" and row["expires"] <= now():
                row["status"] = "expired"
            row["score"] = similarity(query, row["body"])
            rows.append(row)
        return rows

    def draft(self, scope, source, body, origin, confidence):
        revision = (
            1
            + self.db.execute(
                "SELECT count(*) FROM lessons WHERE scope=?", (scope,)
            ).fetchone()[0]
        )
        self.db.execute(
            "INSERT INTO lessons VALUES(NULL,?,?,?,?,?,'pending',NULL,?,?)",
            (scope, source, now(), body, confidence, origin, revision),
        )

    def review(self, scope, lesson, action, body=""):
        require(lesson is not None, "No lesson to review")
        state = lesson["status"]
        if action == "approve":
            require(
                state == "pending" and lesson["confidence"] >= RULES["min_confidence"],
                "Lesson lacks required evidence",
            )
            status = "approved"
        elif action == "reject":
            require(state == "pending", "Only pending lessons can be rejected")
            status = "rejected"
        elif action == "expire":
            require(state == "approved", "Only active lessons can expire")
            status = "expired"
        else:
            require(action == "correct", "Unknown review")
            status = "superseded"
            self.draft(
                scope,
                lesson["source"],
                body,
                "Reviewer correction",
                lesson["confidence"],
            )
        expires = (
            now(RULES["lesson_days"])
            if action == "approve"
            else now()
            if action == "expire"
            else lesson["expires"]
        )
        self.db.execute(
            "UPDATE lessons SET status=?, expires=? WHERE id=? AND scope=?",
            (status, expires, lesson["id"], scope),
        )

    def reset(self, scope):
        for table in ("lessons", "events"):
            self.db.execute(f"DELETE FROM {table} WHERE scope=?", (scope,))
