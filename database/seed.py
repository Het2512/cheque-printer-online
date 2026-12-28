"""Deterministic synthetic data. All names and payments are fictional."""
import csv
import random
from datetime import date
from pathlib import Path

from .db import DB_PATH, connect

SAMPLE_CSV = Path(__file__).resolve().parent.parent / "assets" / "sample_payments.csv"
PAYEES = [f"{first} {last}" for first, last in zip(
    "Aarav Diya Kabir Meera Rohan Isha Vivaan Anaya Neel Tara Dev Sana".split(),
    "Testwala Demoson Samplekar Mockani Fictor Trialia Placer Dummett "
    "Specimen Pretend Imagin Makebe".split())]
PURPOSES = ["Office supplies", "Consulting fee", "Maintenance", "Transport", "Printing"]


def records(prefix, count, seed):
    """Return (reference, payee, paise, ISO date, description) over Jul-Dec 2026."""
    rng = random.Random(seed)
    return [(f"{prefix}-{i + 1:04d}", rng.choice(PAYEES),
             rng.randrange(1_500, 85_000) * 100,
             date(2026, 7 + i % 6, rng.randint(1, 28)).isoformat(),
             rng.choice(PURPOSES)) for i in range(count)]


def seed_database(path=DB_PATH):
    """Load sample payments once, only into an empty payments table."""
    with connect(path) as c:
        if (c.execute("SELECT 1 FROM application_settings WHERE key='sample_seeded'").fetchone()
                or c.execute("SELECT 1 FROM payments LIMIT 1").fetchone()):
            return 0
        rows = records("PAY", 36, seed=7)
        c.executemany("INSERT INTO payments (reference, payee_name, amount_paise, "
                      "payment_date, description) VALUES (?,?,?,?,?)", rows)
        c.execute("INSERT INTO application_settings (key, value) VALUES ('sample_seeded','1')")
        c.execute("INSERT INTO activity_logs (user_id, action, details) VALUES "
                  "((SELECT id FROM users WHERE username='admin'), "
                  "'Sample data loaded', ?)", (f"{len(rows)} synthetic payments",))
        return len(rows)


def write_sample_csv(path=SAMPLE_CSV):
    """Import test file: 30 valid rows and 5 deliberately invalid ones."""
    rows = [[r, p, f"{a / 100:.2f}", date.fromisoformat(d).strftime("%d-%m-%Y"), t]
            for r, p, a, d, t in records("IMP", 30, seed=11)]
    rows += [["IMP-0031", "", "2500.00", "05-12-2026", "Missing payee"],
             ["IMP-0032", "Diya Demoson", "abc", "06-12-2026", "Non-numeric amount"],
             ["IMP-0033", "Neel Specimen", "-900", "07-12-2026", "Negative amount"],
             ["IMP-0034", "Tara Pretend", "1200.00", "31-02-2026", "Impossible date"],
             ["IMP-0001", "Dev Imagin", "3100.00", "08-12-2026", "Duplicate reference"]]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Payment Reference", "Payee Name", "Amount",
                         "Payment Date", "Description"])
        writer.writerows(rows)