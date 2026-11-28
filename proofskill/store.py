import sqlite3
import json
from pathlib import Path
from datetime import datetime, timezone

DB_PATH = Path(__file__).resolve().parent / "data" / "proofofskill.db"


def _conn():
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = _conn()
    conn.execute(
        "CREATE TABLE IF NOT EXISTS analysis (username TEXT PRIMARY KEY, data TEXT NOT NULL, updated_at TEXT NOT NULL)"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS result (username TEXT PRIMARY KEY, data TEXT NOT NULL, updated_at TEXT NOT NULL)"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS challenges (username TEXT PRIMARY KEY, data TEXT NOT NULL, updated_at TEXT NOT NULL)"
    )
    conn.commit()
    conn.close()


def save_analysis(username, data):
    conn = _conn()
    conn.execute(
        "INSERT OR REPLACE INTO analysis (username, data, updated_at) VALUES (?, ?, ?)",
        (username, json.dumps(data), datetime.now(timezone.utc).isoformat()),
    )
    conn.commit()
    conn.close()


def get_analysis(username):
    try:
        conn = _conn()
        row = conn.execute("SELECT data FROM analysis WHERE username = ?", (username,)).fetchone()
        conn.close()
        return json.loads(row["data"]) if row else None
    except Exception:
        return None


def save_result(username, data):
    conn = _conn()
    conn.execute(
        "INSERT OR REPLACE INTO result (username, data, updated_at) VALUES (?, ?, ?)",
        (username, json.dumps(data), datetime.now(timezone.utc).isoformat()),
    )
    conn.commit()
    conn.close()


def get_result(username):
    try:
        conn = _conn()
        row = conn.execute("SELECT data FROM result WHERE username = ?", (username,)).fetchone()
        conn.close()
        return json.loads(row["data"]) if row else None
    except Exception:
        return None


def save_challenges(username, data):
    conn = _conn()
    conn.execute(
        "INSERT OR REPLACE INTO challenges (username, data, updated_at) VALUES (?, ?, ?)",
        (username, json.dumps(data), datetime.now(timezone.utc).isoformat()),
    )
    conn.commit()
    conn.close()


def get_challenges(username):
    try:
        conn = _conn()
        row = conn.execute("SELECT data FROM challenges WHERE username = ?", (username,)).fetchone()
        conn.close()
        return json.loads(row["data"]) if row else None
    except Exception:
        return None
