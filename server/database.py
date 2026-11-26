
import sqlite3
import json
from pathlib import Path

DB_PATH = Path(__file__).parent / "events.db"

CURRENT_MODE = "training"


def set_mode(mode):
    global CURRENT_MODE

    if mode not in ("training", "detection"):
        raise ValueError("Invalid mode")

    CURRENT_MODE = mode


def create_database():
    with sqlite3.connect(DB_PATH, timeout=10) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                data TEXT NOT NULL,
                mode TEXT NOT NULL DEFAULT 'training'
            )
        """)

        columns = [
            row[1]
            for row in connection.execute(
                "PRAGMA table_info(events)"
            )
        ]

        if "mode" not in columns:
            connection.execute("""
                ALTER TABLE events
                ADD COLUMN mode TEXT NOT NULL
                DEFAULT 'training'
            """)


def save_event(event):
    with sqlite3.connect(DB_PATH, timeout=10) as connection:
        connection.execute(
            """
            INSERT INTO events
            (user_id, event_type, timestamp, data, mode)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                event["user_id"],
                event["event_type"],
                event["timestamp"],
                json.dumps(event["data"]),
                CURRENT_MODE
            )
        )


def get_events(mode=None):
    with sqlite3.connect(DB_PATH, timeout=10) as connection:
        connection.row_factory = sqlite3.Row

        if mode is None:
            rows = connection.execute(
                "SELECT * FROM events ORDER BY timestamp, id"
            ).fetchall()
        else:
            rows = connection.execute(
                """
                SELECT * FROM events
                WHERE mode = ?
                ORDER BY timestamp, id
                """,
                (mode,)
            ).fetchall()

    return [dict(row) for row in rows]
