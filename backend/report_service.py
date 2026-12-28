import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Table

from database.db import DB_PATH, connect

from .excel_import import _safe

HEADERS = ["Batch ID", "Reference", "Payee", "Amount (INR)", "Processed", "Status"]


def history_rows(search="", status="", path=DB_PATH):
    with connect(path) as c:
        rows = c.execute(
            "SELECT b.batch_code, p.reference, p.payee_name, p.amount_paise / 100.0, "
            "date(j.updated_at,'localtime'), j.status FROM simulation_jobs j "
            "JOIN batch_items i ON i.id=j.batch_item_id JOIN batches b ON b.id=i.batch_id "
            "JOIN payments p ON p.id=i.payment_id ORDER BY j.id DESC").fetchall()
    text = search.lower()
    return [tuple(r) for r in rows
            if (not status or r[5] == status) and text in " ".join(map(str, r[:3])).lower()]


def export(rows, file_path):
    """Export to .xlsx, .csv or .pdf, chosen by the file extension."""
    if not rows:
        raise ValueError("There is nothing to export.")
    name = str(file_path).lower()
    safe = [[_safe(v) if isinstance(v, str) else v for v in r] for r in rows]
    if name.endswith(".csv"):
        pd.DataFrame(safe, columns=HEADERS).to_csv(file_path, index=False, encoding="utf-8-sig")
    elif name.endswith(".xlsx"):
        pd.DataFrame(safe, columns=HEADERS).to_excel(file_path, index=False)
    elif name.endswith(".pdf"):
        data = [HEADERS] + [[*r[:3], f"{r[3]:,.2f}", *r[4:]] for r in rows]
        table = Table(data, repeatRows=1,
                      style=[("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                             ("FONTSIZE", (0, 0), (-1, -1), 8)])
        styles = getSampleStyleSheet()
        SimpleDocTemplate(str(file_path), pagesize=landscape(A4)).build(
            [Paragraph("Simulation history", styles["Title"]),
             Paragraph("SIMULATION ONLY. Not proof of payment.", styles["BodyText"]), table])
    else:
        raise ValueError("Use a .xlsx, .csv or .pdf file name.")