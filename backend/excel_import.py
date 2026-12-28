import re
from pathlib import Path

import pandas as pd

from database.db import DB_PATH, connect

from .validation import FIELDS

ALIASES = {
    "reference": ("paymentreference", "reference", "refno", "ref", "paymentid"),
    "payee": ("payeename", "payee", "name", "beneficiary", "beneficiaryname"),
    "amount": ("amount", "paymentamount", "amt", "amountinr"),
    "date": ("paymentdate", "date", "valuedate"),
    "description": ("description", "remarks", "narration", "details"),
}


def read_file(path):
    """Read CSV or XLSX as text, skipping completely blank rows."""
    options = {"dtype": str, "keep_default_na": False}
    if Path(path).suffix.lower() == ".csv":
        frame = pd.read_csv(path, encoding="utf-8-sig", skip_blank_lines=False, **options)
    else:
        frame = pd.read_excel(path, **options)
    return frame.fillna("")


def auto_map(columns):
    clean = {re.sub(r"[^a-z]", "", str(c).lower()): c for c in columns}
    return {field: next((clean[a] for a in names if a in clean), None)
            for field, names in ALIASES.items()}


def existing_references(path=DB_PATH):
    with connect(path) as c:
        return [r[0] for r in c.execute("SELECT reference FROM payments")]


def save_valid(results, path=DB_PATH):
    rows = [(r["reference"], r["payee"], r["paise"], r["iso"], r["description"])
            for r in results if not r["errors"]]
    with connect(path) as c:  # one transaction: all rows or none
        c.executemany("INSERT INTO payments (reference, payee_name, amount_paise, "
                      "payment_date, description) VALUES (?,?,?,?,?)", rows)
        c.execute("INSERT INTO activity_logs (action, details) VALUES (?, ?)",
                  ("Payments imported", f"{len(rows)} records"))
    return len(rows)


def _safe(text):
    """Stop spreadsheet apps from running imported text as a formula."""
    return "'" + text if text.startswith(("=", "+", "@")) else text


def export_errors(results, path):
    data = [{"Row": r["row"], **{label: _safe(r[k]) for k, label in FIELDS.items()},
             "Errors": "; ".join(r["errors"])} for r in results if r["errors"]]
    frame = pd.DataFrame(data)
    if str(path).lower().endswith(".csv"):
        frame.to_csv(path, index=False, encoding="utf-8-sig")
    else:
        frame.to_excel(path, index=False)


def save_template(path):
    example = ["EXAMPLE-001", "Sample Payee", "1500.00", "15-12-2026", "Delete this row"]
    pd.DataFrame([example], columns=list(FIELDS.values())).to_excel(path, index=False)