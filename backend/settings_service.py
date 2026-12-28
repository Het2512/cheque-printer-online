import sqlite3
from contextlib import closing

from database.db import DB_PATH, connect
from database.seed import seed_database


def get_settings(path=DB_PATH):
    with connect(path) as c:
        return dict(c.execute("SELECT key, value FROM application_settings").fetchall())


def save_settings(values, path=DB_PATH):
    with connect(path) as c:
        c.executemany("INSERT OR REPLACE INTO application_settings (key, value) VALUES (?,?)",
                      values.items())


def backup(target, path=DB_PATH):
    with closing(sqlite3.connect(path)) as source, closing(sqlite3.connect(target)) as copy:
        source.backup(copy)


def reset_sample_data(path=DB_PATH):
    """Back up first, then replace all payment data with the sample set."""
    backup(f"{path}.before-reset", path)
    with connect(path) as c:
        for table in ("simulation_jobs", "batch_items", "batches", "payments", "activity_logs"):
            c.execute(f"DELETE FROM {table}")
        c.execute("DELETE FROM application_settings WHERE key='sample_seeded'")
    seed_database(path)