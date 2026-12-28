import re
from datetime import datetime
from decimal import Decimal, InvalidOperation

FIELDS = {"reference": "Payment Reference", "payee": "Payee Name", "amount": "Amount",
          "date": "Payment Date", "description": "Description"}


def parse_amount(text):
    """Return paise, or None if not a positive amount with at most 2 decimals."""
    try:
        value = Decimal(text.replace(",", "").replace("₹", "").strip())
        if not value.is_finite() or not 0 < value <= 10**10 or value != round(value, 2):
            return None
    except InvalidOperation:
        return None
    return int(value * 100)


def parse_date(text):
    """Return an ISO date string, or None. Accepts Excel's 'YYYY-MM-DD 00:00:00'."""
    text = re.sub(r" 00:00:00$", "", text.strip())
    for fmt in ("%d-%m-%Y", "%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def validate(rows, existing=()):
    """rows: dicts keyed by FIELDS. existing: references already in the database."""
    saved = {r.lower() for r in existing}
    seen, results = set(), []
    for number, raw in enumerate(rows, start=2):  # row 1 is the header
        row = {k: str(raw.get(k, "")).strip() for k in FIELDS}
        errors = [f"{FIELDS[k]} is missing"
                  for k in ("reference", "payee", "amount", "date") if not row[k]]
        paise, iso = parse_amount(row["amount"]), parse_date(row["date"])
        if row["amount"] and paise is None:
            errors.append("Invalid amount")
        if row["date"] and iso is None:
            errors.append("Invalid date")
        key = row["reference"].lower()
        if key and key in saved:
            errors.append("Reference already saved")
        elif key and key in seen:
            errors.append("Duplicate reference in file")
        seen.add(key)
        results.append({**row, "row": number, "paise": paise, "iso": iso,
                        "errors": errors})
    return results