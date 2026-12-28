from datetime import date

from database.db import DB_PATH, connect

from .payment_service import log

NEXT = {"Draft": "Ready for Review", "Ready for Review": "Approved for Simulation"}


def _add(c, batch_id, payment_ids):
    for pid in payment_ids:
        if not c.execute("UPDATE payments SET status='batched' WHERE id=? AND status='pending'",
                         (pid,)).rowcount:
            raise ValueError("A selected payment is no longer pending.")
        c.execute("INSERT INTO batch_items (batch_id, payment_id) VALUES (?,?)", (batch_id, pid))


def _status(c, batch_id):
    return c.execute("SELECT status FROM batches WHERE id=?", (batch_id,)).fetchone()[0]


def create_batch(payment_ids, path=DB_PATH):
    if not payment_ids:
        raise ValueError("Select at least one payment.")
    with connect(path) as c:  # any error rolls the whole batch back
        number = c.execute("SELECT COALESCE(MAX(id),0)+1 FROM batches").fetchone()[0]
        code = f"BAT-{date.today():%Y%m%d}-{number:03d}"
        batch_id = c.execute("INSERT INTO batches (batch_code) VALUES (?)", (code,)).lastrowid
        _add(c, batch_id, payment_ids)
        log(c, "Batch created", f"{code}: {len(payment_ids)} records")
    return batch_id


def add_to_batch(batch_id, payment_ids, path=DB_PATH):
    with connect(path) as c:
        if _status(c, batch_id) != "Draft":
            raise ValueError("Payments can only be added to a Draft batch.")
        _add(c, batch_id, payment_ids)


def advance(batch_id, path=DB_PATH):
    with connect(path) as c:
        new = NEXT.get(_status(c, batch_id))
        if not new:
            raise ValueError("This batch cannot be advanced here.")
        c.execute("UPDATE batches SET status=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
                  (new, batch_id))
        log(c, "Batch status changed", f"Batch {batch_id}: {new}")


def delete_draft(batch_id, path=DB_PATH):
    with connect(path) as c:
        if _status(c, batch_id) != "Draft":
            raise ValueError("Only Draft batches can be deleted.")
        c.execute("UPDATE payments SET status='pending' WHERE id IN "
                  "(SELECT payment_id FROM batch_items WHERE batch_id=?)", (batch_id,))
        c.execute("DELETE FROM batches WHERE id=?", (batch_id,))
        log(c, "Draft batch deleted", f"Batch {batch_id}")


def list_batches(path=DB_PATH):
    with connect(path) as c:
        return [dict(r) for r in c.execute(
            "SELECT b.id, b.batch_code, b.status, COUNT(i.id) records, "
            "COALESCE(SUM(p.amount_paise),0) total, date(b.created_at,'localtime') created "
            "FROM batches b LEFT JOIN batch_items i ON i.batch_id=b.id "
            "LEFT JOIN payments p ON p.id=i.payment_id GROUP BY b.id ORDER BY b.id DESC")]


def batch_payments(batch_id, path=DB_PATH):
    with connect(path) as c:
        return [dict(r) for r in c.execute(
            "SELECT p.* FROM payments p JOIN batch_items i ON i.payment_id=p.id "
            "WHERE i.batch_id=? ORDER BY i.id", (batch_id,))]