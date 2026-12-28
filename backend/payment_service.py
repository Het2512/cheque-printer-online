from database.db import DB_PATH, connect

from .validation import validate


def log(c, action, details):
    c.execute("INSERT INTO activity_logs (action, details) VALUES (?, ?)", (action, details))


def list_payments(search="", status="", start=None, end=None, path=DB_PATH):
    """start and end are ISO dates."""
    sql, args = "SELECT * FROM payments WHERE 1=1", []
    if search:
        sql += " AND (instr(lower(payee_name), ?) OR instr(lower(reference), ?))"
        args += [search.lower()] * 2
    for clause, value in ((" AND status = ?", status), (" AND payment_date >= ?", start),
                          (" AND payment_date <= ?", end)):
        if value:
            sql, args = sql + clause, args + [value]
    with connect(path) as c:
        return [dict(r) for r in c.execute(sql + " ORDER BY id DESC", args)]


def save_payment(data, payment_id=None, path=DB_PATH):
    """Add, or edit a pending payment. data is keyed like validation.FIELDS."""
    with connect(path) as c:
        others = [r[0] for r in c.execute(
            "SELECT reference FROM payments WHERE id IS NOT ?", (payment_id,))]
        r = validate([data], others)[0]
        if r["errors"]:
            raise ValueError("\n".join(r["errors"]))
        values = (r["reference"], r["payee"], r["paise"], r["iso"], r["description"])
        if payment_id is None:
            c.execute("INSERT INTO payments (reference, payee_name, amount_paise, "
                      "payment_date, description) VALUES (?,?,?,?,?)", values)
        elif not c.execute(
                "UPDATE payments SET reference=?, payee_name=?, amount_paise=?, "
                "payment_date=?, description=?, updated_at=CURRENT_TIMESTAMP "
                "WHERE id=? AND status='pending'", (*values, payment_id)).rowcount:
            raise ValueError("Only pending payments can be edited.")
        log(c, "Payment saved", r["reference"])


def delete_payment(payment_id, path=DB_PATH):
    with connect(path) as c:
        if not c.execute("DELETE FROM payments WHERE id=? AND status='pending'",
                         (payment_id,)).rowcount:
            raise ValueError("Only pending payments can be deleted.")
        log(c, "Payment deleted", f"ID {payment_id}")