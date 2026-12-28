import sqlite3
from contextlib import contextmanager
from pathlib import Path

from .models import SCHEMA

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "chequeflow.db"
DEFAULTS = {"profile_name": "Administrator", "currency": "INR",
            "date_format": "DD-MM-YYYY", "theme": "light"}


@contextmanager
def connect(path=DB_PATH):
    """Yield a connection; commit on success, roll back on error, always close."""
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def init_db(path=DB_PATH):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with connect(path) as conn:
        conn.executescript(SCHEMA)
        conn.execute("INSERT OR IGNORE INTO users (username, display_name) "
                     "VALUES ('admin', 'Administrator')")
        conn.executemany("INSERT OR IGNORE INTO application_settings (key, value) "
                         "VALUES (?, ?)", DEFAULTS.items())
