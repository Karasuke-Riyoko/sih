"""
SQLite persistence layer.

SQLite is used so the platform runs with zero database setup - a hard requirement for
a hackathon demo and for offline evaluation. Every statement is plain SQL through
parameterised queries, so moving to PostgreSQL for a departmental deployment means
changing the connection factory and nothing else.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import threading
from datetime import datetime, timezone

DB_PATH = os.environ.get(
    "SANKHYA_DB",
    os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                 "instance", "sankhya.db"))

_local = threading.local()

SCHEMA = """
CREATE TABLE IF NOT EXISTS officials (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    emp_code            TEXT UNIQUE NOT NULL,
    name                TEXT NOT NULL,
    email               TEXT UNIQUE NOT NULL,
    password_hash       TEXT NOT NULL,
    role_id             TEXT NOT NULL,
    designation         TEXT,
    department          TEXT NOT NULL,
    location            TEXT,
    years_experience    REAL DEFAULT 0,
    years_in_role       REAL DEFAULT 0,
    qualification       TEXT,
    specialisation      TEXT,
    current_assignment  TEXT,
    preferred_language  TEXT DEFAULT 'English',
    is_admin            INTEGER DEFAULT 0,
    igot_user_id        TEXT,
    created_at          TEXT NOT NULL,
    updated_at          TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS trainings (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    official_id  INTEGER NOT NULL REFERENCES officials(id) ON DELETE CASCADE,
    course_id    TEXT,
    title        TEXT,
    year         INTEGER,
    notes        TEXT
);

CREATE TABLE IF NOT EXISTS self_assessment (
    official_id   INTEGER NOT NULL REFERENCES officials(id) ON DELETE CASCADE,
    competency_id TEXT NOT NULL,
    level         REAL NOT NULL,
    updated_at    TEXT NOT NULL,
    PRIMARY KEY (official_id, competency_id)
);

CREATE TABLE IF NOT EXISTS competency_scores (
    official_id   INTEGER NOT NULL REFERENCES officials(id) ON DELETE CASCADE,
    competency_id TEXT NOT NULL,
    score         REAL NOT NULL,
    source        TEXT,
    updated_at    TEXT NOT NULL,
    PRIMARY KEY (official_id, competency_id)
);

CREATE TABLE IF NOT EXISTS enrolments (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    official_id   INTEGER NOT NULL REFERENCES officials(id) ON DELETE CASCADE,
    course_id     TEXT NOT NULL,
    status        TEXT NOT NULL DEFAULT 'enrolled',
    progress      REAL DEFAULT 0,
    hours         REAL DEFAULT 0,
    pre_score     REAL,
    post_score    REAL,
    enrolled_on   TEXT NOT NULL,
    completed_on  TEXT,
    source        TEXT DEFAULT 'platform',
    UNIQUE (official_id, course_id)
);

CREATE TABLE IF NOT EXISTS assessments (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    official_id       INTEGER NOT NULL REFERENCES officials(id) ON DELETE CASCADE,
    title             TEXT,
    source_name       TEXT,
    engine            TEXT,
    questions_json    TEXT NOT NULL,
    meta_json         TEXT,
    result_json       TEXT,
    score             REAL,
    created_at        TEXT NOT NULL,
    submitted_at      TEXT
);

CREATE TABLE IF NOT EXISTS sessions (
    token       TEXT PRIMARY KEY,
    official_id INTEGER NOT NULL REFERENCES officials(id) ON DELETE CASCADE,
    created_at  TEXT NOT NULL,
    expires_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_log (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    official_id INTEGER,
    action      TEXT NOT NULL,
    detail      TEXT,
    ts          TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_enrol_official ON enrolments(official_id);
CREATE INDEX IF NOT EXISTS idx_train_official ON trainings(official_id);
CREATE INDEX IF NOT EXISTS idx_assess_official ON assessments(official_id);
"""


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def get_conn():
    conn = getattr(_local, "conn", None)
    if conn is None:
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        conn = sqlite3.connect(DB_PATH, timeout=20, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        _local.conn = conn
    return conn


def init_db():
    conn = get_conn()
    conn.executescript(SCHEMA)
    conn.commit()


def query(sql, args=(), one=False):
    cur = get_conn().execute(sql, args)
    rows = cur.fetchall()
    cur.close()
    if one:
        return dict(rows[0]) if rows else None
    return [dict(r) for r in rows]


def execute(sql, args=()):
    conn = get_conn()
    cur = conn.execute(sql, args)
    conn.commit()
    last = cur.lastrowid
    cur.close()
    return last


# ---------------------------------------------------------------------------------
#  Password hashing (PBKDF2-HMAC-SHA256, stdlib only)
# ---------------------------------------------------------------------------------

def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 120_000)
    return f"pbkdf2_sha256$120000${salt}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, iters, salt, digest = stored.split("$")
        dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), int(iters))
        return hmac.compare_digest(dk.hex(), digest)
    except (ValueError, AttributeError):
        return False


# ---------------------------------------------------------------------------------
#  Domain helpers
# ---------------------------------------------------------------------------------

def official_by_id(official_id):
    return query("SELECT * FROM officials WHERE id = ?", (official_id,), one=True)


def official_by_login(identifier):
    return query(
        "SELECT * FROM officials WHERE lower(email) = lower(?) OR lower(emp_code) = lower(?)",
        (identifier, identifier), one=True)


def trainings_for(official_id):
    return query("SELECT * FROM trainings WHERE official_id = ? ORDER BY year DESC",
                 (official_id,))


def self_assessment_for(official_id):
    rows = query("SELECT competency_id, level FROM self_assessment WHERE official_id = ?",
                 (official_id,))
    return {r["competency_id"]: r["level"] for r in rows}


def competency_scores_for(official_id):
    rows = query("SELECT competency_id, score FROM competency_scores WHERE official_id = ?",
                 (official_id,))
    return {r["competency_id"]: r["score"] for r in rows}


def enrolments_for(official_id):
    return query("SELECT * FROM enrolments WHERE official_id = ? ORDER BY enrolled_on DESC",
                 (official_id,))


def all_enrolments():
    return query("SELECT * FROM enrolments")


def all_officials():
    return query("SELECT * FROM officials ORDER BY id")


def official_payload(row):
    """Shape an officials row into the dict the AI engines expect."""
    oid = row["id"]
    return {
        "id": oid,
        "name": row["name"],
        "emp_code": row["emp_code"],
        "email": row["email"],
        "role_id": row["role_id"],
        "designation": row["designation"],
        "department": row["department"],
        "location": row["location"],
        "years_experience": row["years_experience"],
        "years_in_role": row["years_in_role"],
        "qualification": row["qualification"],
        "specialisation": row["specialisation"],
        "current_assignment": row["current_assignment"],
        "preferred_language": row["preferred_language"],
        "is_admin": bool(row["is_admin"]),
        "trainings": [
            {"course_id": t["course_id"], "title": t["title"], "year": t["year"],
             "notes": t["notes"]}
            for t in trainings_for(oid)
        ],
        "self_assessment": self_assessment_for(oid),
        "assessment_scores": competency_scores_for(oid),
    }


def log(official_id, action, detail=""):
    execute("INSERT INTO audit_log (official_id, action, detail, ts) VALUES (?,?,?,?)",
            (official_id, action, json.dumps(detail) if not isinstance(detail, str) else detail,
             now_iso()))
