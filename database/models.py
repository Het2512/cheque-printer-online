"""SQLite schema. Money is stored as integer paise; dates as ISO-8601 text."""
_TS = """created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"""

SCHEMA = f"""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY, username TEXT NOT NULL UNIQUE,
    display_name TEXT NOT NULL, {_TS});
CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY, reference TEXT NOT NULL UNIQUE COLLATE NOCASE,
    payee_name TEXT NOT NULL,
    amount_paise INTEGER NOT NULL CHECK (amount_paise > 0),
    payment_date TEXT NOT NULL, description TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending','batched','simulated','failed','uncertain')),
    {_TS});
CREATE TABLE IF NOT EXISTS batches (
    id INTEGER PRIMARY KEY, batch_code TEXT NOT NULL UNIQUE,
    status TEXT NOT NULL DEFAULT 'Draft' CHECK (status IN ('Draft',
        'Ready for Review','Approved for Simulation','Completed',
        'Needs Reconciliation')),
    created_by INTEGER REFERENCES users(id), {_TS});
CREATE TABLE IF NOT EXISTS batch_items (
    id INTEGER PRIMARY KEY,
    batch_id INTEGER NOT NULL REFERENCES batches(id) ON DELETE CASCADE,
    payment_id INTEGER NOT NULL UNIQUE REFERENCES payments(id) ON DELETE RESTRICT,
    {_TS});
CREATE TABLE IF NOT EXISTS simulation_jobs (
    id INTEGER PRIMARY KEY,
    batch_item_id INTEGER NOT NULL UNIQUE REFERENCES batch_items(id) ON DELETE RESTRICT,
    status TEXT NOT NULL CHECK (status IN ('queued','success','failed','uncertain')),
    message TEXT NOT NULL DEFAULT '', {_TS});
CREATE TABLE IF NOT EXISTS activity_logs (
    id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES users(id),
    action TEXT NOT NULL, details TEXT NOT NULL DEFAULT '', {_TS});
CREATE TABLE IF NOT EXISTS application_settings (
    key TEXT PRIMARY KEY, value TEXT NOT NULL, {_TS});
"""
