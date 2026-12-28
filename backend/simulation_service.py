"""Simulated printing only. Each batch item gets one job and is never retried."""
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table

from database.db import DB_PATH, connect

from .dashboard_service import format_inr
from .payment_service import log

DISCLAIMER = "SIMULATION ONLY. Not a valid cheque or proof of payment. Nothing was printed or paid."


def start_run(batch_id, path=DB_PATH):
    """Queue every item of an approved batch. Returns the job ids."""
    with connect(path) as c:
        status = c.execute("SELECT status FROM batches WHERE id=?", (batch_id,)).fetchone()
        if not status or status[0] != "Approved for Simulation":
            raise ValueError("Only an 'Approved for Simulation' batch can be run.")
        c.execute("INSERT INTO simulation_jobs (batch_item_id, status) "
                  "SELECT id, 'queued' FROM batch_items WHERE batch_id=? ORDER BY id", (batch_id,))
        log(c, "Simulation started", f"Batch {batch_id}")
        return [r[0] for r in c.execute(
            "SELECT j.id FROM simulation_jobs j JOIN batch_items i ON i.id=j.batch_item_id "
            "WHERE i.batch_id=? ORDER BY j.id", (batch_id,))]


def _finish(c, job_id, status, message):
    c.execute("UPDATE simulation_jobs SET status=?, message=?, updated_at=CURRENT_TIMESTAMP "
              "WHERE id=?", (status, message, job_id))
    pid, batch_id = c.execute(
        "SELECT i.payment_id, i.batch_id FROM simulation_jobs j "
        "JOIN batch_items i ON i.id=j.batch_item_id WHERE j.id=?", (job_id,)).fetchone()
    c.execute("UPDATE payments SET status=? WHERE id=?",
              ("simulated" if status == "success" else status, pid))
    states = {r[0] for r in c.execute(
        "SELECT j.status FROM simulation_jobs j JOIN batch_items i ON i.id=j.batch_item_id "
        "WHERE i.batch_id=?", (batch_id,))}
    if "queued" not in states:
        final = "Completed" if states == {"success"} else "Needs Reconciliation"
        c.execute("UPDATE batches SET status=? WHERE id=?", (final, batch_id))
        log(c, "Simulation finished", f"Batch {batch_id}: {final}")


def process_job(job_id, position, demo_failures=False, path=DB_PATH):
    """With demo_failures, every 7th job fails and every 5th is uncertain."""
    status, message = "success", "Simulated successfully"
    if demo_failures and position % 7 == 0:
        status, message = "failed", "Demo failure"
    elif demo_failures and position % 5 == 0:
        status, message = "uncertain", "Demo: outcome unknown, not retried"
    with connect(path) as c:
        if c.execute("SELECT status FROM simulation_jobs WHERE id=?",
                     (job_id,)).fetchone()[0] == "queued":
            _finish(c, job_id, status, message)


def recover_interrupted(path=DB_PATH):
    """Jobs left queued by a closed app are uncertain. They are not run again."""
    with connect(path) as c:
        for (job_id,) in c.execute(
                "SELECT id FROM simulation_jobs WHERE status='queued'").fetchall():
            _finish(c, job_id, "uncertain", "Run interrupted, not retried")


def history(batch_id=None, path=DB_PATH):
    with connect(path) as c:
        return [dict(r) for r in c.execute(
            "SELECT j.id, b.batch_code, p.reference, p.payee_name, p.amount_paise, j.status, "
            "j.message FROM simulation_jobs j JOIN batch_items i ON i.id=j.batch_item_id "
            "JOIN batches b ON b.id=i.batch_id JOIN payments p ON p.id=i.payment_id "
            "WHERE ? IS NULL OR b.id=? ORDER BY j.id", (batch_id, batch_id))]


def export_report(batch_id, file_path, path=DB_PATH):
    jobs = history(batch_id, path)
    if not jobs:
        raise ValueError("This batch has not been simulated yet.")
    styles = getSampleStyleSheet()
    rows = [["Reference", "Payee", "Amount", "Result"]] + [
        [j["reference"], Paragraph(escape(j["payee_name"]), styles["BodyText"]),
         format_inr(j["amount_paise"]).replace("₹", "INR "), j["status"]] for j in jobs]
    table = Table(rows, colWidths=[110, 190, 100, 70], repeatRows=1,
                  style=[("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                         ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DDE3EE")),
                         ("VALIGN", (0, 0), (-1, -1), "TOP")])

    def footer(canvas, _doc):
        canvas.setFont("Helvetica-Bold", 8)
        canvas.drawCentredString(297, 30, DISCLAIMER)

    SimpleDocTemplate(str(file_path)).build(
        [Paragraph(f"Simulation report: {jobs[0]['batch_code']}", styles["Title"]),
         Paragraph(DISCLAIMER, styles["BodyText"]), Spacer(1, 12), table],
        onFirstPage=footer, onLaterPages=footer)