from database.db import DB_PATH, connect


def format_inr(paise: int) -> str:
    """Indian digit grouping, e.g. 12345678 paise -> ₹1,23,456.78."""
    rupees, p = divmod(paise, 100)
    s = str(rupees)
    head, tail = s[:-3], s[-3:]
    groups = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return f"₹{','.join(groups + [tail])}.{p:02d}"


def get_dashboard(path=DB_PATH) -> dict:
    with connect(path) as c:
        def one(sql):
            return c.execute(sql).fetchone()[0]
        return {
            "payments": one("SELECT COUNT(*) FROM payments"),
            "batches": one("SELECT COUNT(*) FROM batches"),
            "pending": one("SELECT COUNT(*) FROM payments WHERE status='pending'"),
            "success": one("SELECT COUNT(*) FROM simulation_jobs WHERE status='success'"),
            "failed": one("SELECT COUNT(*) FROM payments WHERE status='failed'"),
            "amount": one("SELECT COALESCE(SUM(amount_paise),0) FROM payments"),
            # latest six months that have data, oldest first
            "monthly": [tuple(r) for r in c.execute(
                "SELECT substr(payment_date,1,7) m, SUM(amount_paise) FROM payments "
                "GROUP BY m ORDER BY m DESC LIMIT 6")][::-1],
            "activity": [tuple(r) for r in c.execute(
                "SELECT strftime('%d-%m-%Y %H:%M', created_at, 'localtime'), action, details "
                "FROM activity_logs ORDER BY id DESC LIMIT 10")],
        }