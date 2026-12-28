
import csv
import io
import os
import sqlite3

from datetime import date, datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from reportlab.pdfgen import canvas
from reportlab.lib.units import mm


# =====================================================
# CONFIGURATION
# =====================================================

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"

DB = Path(
    os.getenv(
        "CHEQUEFLOW_DB",
        str(ROOT / "data" / "web_chequeflow.db")
    )
)

DB.parent.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="ChequeFlow Web")


# =====================================================
# DATABASE
# =====================================================

def conn():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys = ON")
    return c


def init():
    with conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS payments(
            id INTEGER PRIMARY KEY,
            reference TEXT UNIQUE COLLATE NOCASE NOT NULL,
            payee_name TEXT NOT NULL,
            amount_paise INTEGER NOT NULL CHECK(amount_paise>0),
            payment_date TEXT NOT NULL,
            description TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'pending',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS batches(
            id INTEGER PRIMARY KEY,
            batch_code TEXT UNIQUE NOT NULL,
            status TEXT DEFAULT 'Draft',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS batch_items(
            id INTEGER PRIMARY KEY,
            batch_id INTEGER REFERENCES batches(id) ON DELETE CASCADE,
            payment_id INTEGER UNIQUE REFERENCES payments(id)
        );

        CREATE TABLE IF NOT EXISTS activity_logs(
            id INTEGER PRIMARY KEY,
            action TEXT,
            details TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        """)

        if c.execute(
            "SELECT COUNT(*) FROM payments"
        ).fetchone()[0] == 0:

            samples = [
                ("PAY-1001", "Aarav Demo", 1250000,
                 "2026-12-10", "Office supplies"),
                ("PAY-1002", "Diya Sample", 875500,
                 "2026-12-12", "Consulting"),
                ("PAY-1003", "Kabir Test", 2300000,
                 "2026-12-14", "Maintenance")
            ]

            c.executemany(
                """INSERT INTO payments
                (reference,payee_name,amount_paise,
                payment_date,description)
                VALUES(?,?,?,?,?)""",
                samples
            )

            c.execute(
                """INSERT INTO activity_logs(action,details)
                VALUES('Sample data loaded',
                '3 fictional demo payments')"""
            )


def log(c, action, details):
    c.execute(
        "INSERT INTO activity_logs(action,details) VALUES(?,?)",
        (action, details)
    )


@app.on_event("startup")
def startup():
    init()


# =====================================================
# PAYMENT MODEL
# =====================================================

class Payment(BaseModel):
    reference: str
    payee: str
    amount: float
    date: str
    description: str = ""


# =====================================================
# DASHBOARD
# =====================================================

@app.get("/api/dashboard")
def dashboard():

    with conn() as c:

        return {
            "payments": c.execute(
                "SELECT COUNT(*) FROM payments"
            ).fetchone()[0],

            "batches": c.execute(
                "SELECT COUNT(*) FROM batches"
            ).fetchone()[0],

            "pending": c.execute(
                "SELECT COUNT(*) FROM payments "
                "WHERE status='pending'"
            ).fetchone()[0],

            "amount": c.execute(
                "SELECT COALESCE(SUM(amount_paise),0) "
                "FROM payments"
            ).fetchone()[0],

            "activity": [
                dict(r) for r in c.execute(
                    """SELECT created_at time,action,details
                    FROM activity_logs
                    ORDER BY id DESC LIMIT 10"""
                )
            ]
        }


# =====================================================
# PAYMENTS
# =====================================================

@app.get("/api/payments")
def payments(search: str = ""):

    with conn() as c:

        return [
            dict(r) for r in c.execute(
                """SELECT * FROM payments
                WHERE lower(reference) LIKE ?
                OR lower(payee_name) LIKE ?
                ORDER BY id DESC""",
                (
                    "%" + search.lower() + "%",
                    "%" + search.lower() + "%"
                )
            )
        ]


@app.post("/api/payments")
def add_payment(p: Payment):

    if not p.reference.strip() or not p.payee.strip():
        raise HTTPException(
            400,
            "Reference and payee are required."
        )

    if p.amount <= 0:
        raise HTTPException(
            400,
            "Amount must be greater than zero."
        )

    try:
        date.fromisoformat(p.date)
    except ValueError:
        raise HTTPException(
            400,
            "Choose a valid payment date."
        )

    try:
        with conn() as c:

            c.execute(
                """INSERT INTO payments
                (reference,payee_name,amount_paise,
                payment_date,description)
                VALUES(?,?,?,?,?)""",
                (
                    p.reference.strip(),
                    p.payee.strip(),
                    round(p.amount * 100),
                    p.date,
                    p.description.strip()
                )
            )

            log(c, "Payment created", p.reference.strip())

    except sqlite3.IntegrityError:
        raise HTTPException(
            409,
            "That payment reference already exists."
        )

    return {"ok": True}


@app.delete("/api/payments/{pid}")
def delete_payment(pid: int):

    with conn() as c:

        r = c.execute(
            """DELETE FROM payments
            WHERE id=? AND status='pending'""",
            (pid,)
        )

        if not r.rowcount:
            raise HTTPException(
                400,
                "Only pending payments can be deleted."
            )

        log(c, "Payment deleted", f"Payment ID {pid}")

    return {"ok": True}


# =====================================================
# BATCH MANAGEMENT
# =====================================================

@app.get("/api/batches")
def batches():

    with conn() as c:

        return [
            dict(r) for r in c.execute(
                """SELECT b.id,b.batch_code,b.status,
                COUNT(i.id) records,
                COALESCE(SUM(p.amount_paise),0) total,
                date(b.created_at) created
                FROM batches b
                LEFT JOIN batch_items i ON i.batch_id=b.id
                LEFT JOIN payments p ON p.id=i.payment_id
                GROUP BY b.id
                ORDER BY b.id DESC"""
            )
        ]


@app.post("/api/batches")
def create_batch():

    with conn() as c:

        ids = [
            r[0] for r in c.execute(
                "SELECT id FROM payments WHERE status='pending'"
            )
        ]

        if not ids:
            raise HTTPException(
                400,
                "There are no pending payments to batch."
            )

        n = c.execute(
            "SELECT COUNT(*) FROM batches"
        ).fetchone()[0] + 1

        code = f"BAT-{date.today():%Y%m%d}-{n:03d}"

        bid = c.execute(
            "INSERT INTO batches(batch_code) VALUES(?)",
            (code,)
        ).lastrowid

        c.executemany(
            """INSERT INTO batch_items(batch_id,payment_id)
            VALUES(?,?)""",
            [(bid, i) for i in ids]
        )

        c.executemany(
            "UPDATE payments SET status='batched' WHERE id=?",
            [(i,) for i in ids]
        )

        log(
            c,
            "Batch created",
            f"{code}: {len(ids)} payments"
        )

    return {
        "id": bid,
        "batch_code": code
    }


@app.post("/api/batches/{bid}/advance")
def advance_batch(bid: int):

    with conn() as c:

        r = c.execute(
            "SELECT status FROM batches WHERE id=?",
            (bid,)
        ).fetchone()

        if not r:
            raise HTTPException(404, "Batch not found.")

        nxt = {
            "Draft": "Ready for Review",
            "Ready for Review": "Approved"
        }.get(r["status"])

        if not nxt:
            raise HTTPException(
                400,
                "This batch cannot be advanced."
            )

        c.execute(
            "UPDATE batches SET status=? WHERE id=?",
            (nxt, bid)
        )

        log(
            c,
            "Batch status changed",
            f"{bid}: {nxt}"
        )

    return {"status": nxt}


# =====================================================
# CSV IMPORT
# =====================================================

@app.post("/api/import")
async def import_csv(file: UploadFile = File(...)):

    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            400,
            "Please upload a CSV file."
        )

    try:
        content = (await file.read()).decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(content))

    except Exception:
        raise HTTPException(
            400,
            "Could not read this CSV file."
        )

    def pick(row, *keys):

        norm = {
            "".join(k.lower().split()).replace("_", ""): v
            for k, v in row.items() if k
        }

        for k in keys:
            if k in norm:
                return (norm[k] or "").strip()

        return ""

    imported = 0
    rejected = 0

    with conn() as c:

        for row in reader:

            ref = pick(
                row,
                "paymentreference",
                "reference",
                "refno",
                "ref"
            )

            payee = pick(
                row,
                "payeename",
                "payee",
                "name"
            )

            amt = pick(
                row,
                "amount",
                "paymentamount",
                "amt"
            ).replace(",", "").replace("₹", "")

            rawdate = pick(
                row,
                "paymentdate",
                "date"
            )

            desc = pick(
                row,
                "description",
                "remarks",
                "narration"
            )

            try:

                amount = round(float(amt) * 100)

                if (
                    len(rawdate) == 10
                    and rawdate[4:5] == "-"
                ):
                    dt = date.fromisoformat(rawdate)
                else:
                    dt = datetime.strptime(
                        rawdate,
                        "%d-%m-%Y"
                    ).date()

                if not ref or not payee or amount <= 0:
                    raise ValueError()

                c.execute(
                    """INSERT INTO payments
                    (reference,payee_name,amount_paise,
                    payment_date,description)
                    VALUES(?,?,?,?,?)""",
                    (
                        ref,
                        payee,
                        amount,
                        dt.isoformat(),
                        desc
                    )
                )

                imported += 1

            except Exception:
                rejected += 1

        log(
            c,
            "CSV import",
            f"{imported} imported, {rejected} rejected"
        )

    return {
        "imported": imported,
        "rejected": rejected
    }


# =====================================================
# CHEQUE PRINTING
# =====================================================

class ChequeRequest(BaseModel):

    account_payee: bool = True
    date: str
    payee: str
    amount: float
    amount_words: str = ""
    bank_name: str = ""

    offset_x_mm: float = 0
    offset_y_mm: float = 0

    test_mode: bool = False


def amount_to_words_inr(value: float) -> str:

    ones = [
        "zero", "one", "two", "three", "four",
        "five", "six", "seven", "eight", "nine",
        "ten", "eleven", "twelve", "thirteen",
        "fourteen", "fifteen", "sixteen",
        "seventeen", "eighteen", "nineteen"
    ]

    tens = [
        "", "", "twenty", "thirty", "forty",
        "fifty", "sixty", "seventy", "eighty",
        "ninety"
    ]

    def under1000(n):

        parts = []

        if n >= 100:
            parts += [
                ones[n // 100],
                "hundred"
            ]
            n %= 100

        if n >= 20:
            parts.append(tens[n // 10])

            if n % 10:
                parts.append(ones[n % 10])

        elif n:
            parts.append(ones[n])

        return " ".join(parts)

    def indian(n):

        if n == 0:
            return "zero"

        parts = []

        for unit, base in [
            ("crore", 10000000),
            ("lakh", 100000),
            ("thousand", 1000),
            ("", 1)
        ]:

            q, n = divmod(n, base)

            if q:
                parts.append(
                    under1000(q)
                    + ((" " + unit) if unit else "")
                )

        return " ".join(parts)

    rupees = int(value)
    paise = round((value - rupees) * 100)

    result = indian(rupees) + " rupees"

    if paise:
        result += " and " + indian(paise) + " paise"

    return result + " only"


@app.post("/api/cheques/print-ready")
def cheque_print_ready(req: ChequeRequest):

    if not req.payee.strip():
        raise HTTPException(
            400,
            "Payee name is required."
        )

    if req.amount <= 0 or req.amount > 999999999:
        raise HTTPException(
            400,
            "Enter a valid amount."
        )

    try:
        cheque_date = date.fromisoformat(req.date)

    except ValueError:
        raise HTTPException(
            400,
            "Choose a valid date."
        )

    words = (
        req.amount_words.strip()
        or amount_to_words_inr(req.amount)
    )

    # Date format: 2 8 1 2 2 0 2 6
    date_text = " ".join(
        cheque_date.strftime("%d%m%Y")
    )

    buffer = io.BytesIO()

    # Exact cheque page dimensions: 202 x 92 mm
    page_width = 202 * mm
    page_height = 92 * mm

    c = canvas.Canvas(
        buffer,
        pagesize=(page_width, page_height)
    )

    c.setTitle("ChequeFlow Cheque")

    c.saveState()

    c.translate(
        req.offset_x_mm * mm,
        req.offset_y_mm * mm
    )

    if req.test_mode:

        c.setFont("Helvetica-Bold", 12)

        c.drawCentredString(
            page_width / 2,
            page_height / 2,
            "TEST PRINT - ORDINARY PAPER ONLY"
        )

    else:

        c.setFillColorRGB(0, 0, 0)

               # ---------------------------------------------
        # A/C PAYEE CROSSING - CORRECT DIRECTION
        # ---------------------------------------------

        if req.account_payee:

            c.saveState()

            c.setStrokeColorRGB(0, 0, 0)
            c.setFillColorRGB(0, 0, 0)
            c.setLineWidth(0.75)

            # Both lines rise from bottom-left to top-right.
            # Equal length and perfectly parallel.

            x1 = 2 * mm
            y1 = 65 * mm

            dx = 32 * mm
            dy = 21 * mm

            gap = 4 * mm

            # First line
            c.line(
                x1, y1,
                x1 + dx, y1 + dy
            )

            # Second parallel line
            c.line(
                x1, y1 - gap,
                x1 + dx, y1 + dy - gap
            )

            # A/C PAYEE ONLY text between the lines
            c.saveState()

            c.translate(
                9 * mm,
                68 * mm
            )

            c.rotate(33.25)

            c.setFont("Helvetica-Bold", 6)

            c.drawString(
                0,
                0,
                "A/C PAYEE ONLY"
            )

            c.restoreState()
            c.restoreState()

        # ---------------------------------------------
        # DATE - UPPER RIGHT
        # ---------------------------------------------

        c.setFont("Helvetica", 10)

        c.drawRightString(
            178 * mm,
            83 * mm,
            date_text
        )

        # ---------------------------------------------
        # PAYEE NAME
        # ---------------------------------------------

        c.setFont("Helvetica", 10)

        c.drawString(
            37 * mm,
            70 * mm,
            req.payee.strip()[:60]
        )

        # ---------------------------------------------
        # AMOUNT IN WORDS
        # ---------------------------------------------

        c.drawString(
            37 * mm,
            57 * mm,
            words[:115]
        )

        # ---------------------------------------------
        # AMOUNT IN DIGITS - RIGHT SIDE
        # ---------------------------------------------

        c.setFont("Helvetica", 10)

        c.drawRightString(
            178 * mm,
            49 * mm,
            f"**{req.amount:,.2f}/-"
        )

    c.restoreState()

    c.showPage()
    c.save()

    pdf = buffer.getvalue()

    filename = (
        "chequeflow-test-print.pdf"
        if req.test_mode
        else "chequeflow-cheque-print.pdf"
    )

    return Response(
        pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition":
            f'inline; filename="{filename}"'
        }
    )


# =====================================================
# WEBSITE
# =====================================================

@app.get("/")
def home():

    return FileResponse(
        WEB / "index.html"
    )


app.mount(
    "/static",
    StaticFiles(directory=WEB),
    name="static"
)
