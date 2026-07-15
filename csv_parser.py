"""
Turns an uploaded CSV into grouped invoice records.

Expected columns (header row required, case-insensitive):
    client_name      - required
    client_email      - required
    description       - required (line item description)
    rate               - required (numeric, price per unit)
    quantity           - optional, defaults to 1
    due_date           - optional, e.g. 2026-08-10. Defaults to today + terms.
    invoice_id         - optional. Rows sharing the same invoice_id (or, if
                          absent, the same client_email) are grouped into a
                          single invoice as separate line items.
    notes               - optional, appended as a note on the invoice.

Any unrecognized columns are ignored so this tolerates messy real-world
exports rather than rejecting them outright.
"""
import csv
import io
from datetime import datetime, timedelta

REQUIRED_COLUMNS = {"client_name", "client_email", "description", "rate"}


class CSVParseError(Exception):
    pass


def _normalize_headers(fieldnames):
    return {name: name.strip().lower().replace(" ", "_") for name in fieldnames if name}


def parse_csv(file_bytes, payment_terms_days=30):
    """Parse raw CSV bytes into a list of grouped invoice dicts.

    Returns: list of dicts:
        {
          "group_key": str,
          "client_name": str,
          "client_email": str,
          "due_date": "YYYY-MM-DD",
          "notes": str,
          "line_items": [{"description": str, "rate": float, "quantity": float, "amount": float}, ...],
          "total": float
        }
    """
    try:
        text = file_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = file_bytes.decode("latin-1")

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise CSVParseError("The file doesn't look like a CSV — no header row found.")

    header_map = _normalize_headers(reader.fieldnames)
    normalized_present = set(header_map.values())
    missing = REQUIRED_COLUMNS - normalized_present
    if missing:
        raise CSVParseError(
            f"Missing required column(s): {', '.join(sorted(missing))}. "
            f"Found columns: {', '.join(reader.fieldnames)}"
        )

    groups = {}
    order = []
    row_num = 1

    for raw_row in reader:
        row_num += 1
        row = {header_map.get(k, k): (v.strip() if isinstance(v, str) else v)
               for k, v in raw_row.items() if k}

        client_name = row.get("client_name", "").strip()
        client_email = row.get("client_email", "").strip()
        description = row.get("description", "").strip()
        rate_raw = row.get("rate", "").strip()

        if not client_name or not client_email or not description or not rate_raw:
            # Skip fully blank rows silently, flag partial ones
            if any([client_name, client_email, description, rate_raw]):
                raise CSVParseError(f"Row {row_num}: missing required data.")
            continue

        try:
            rate = float(rate_raw.replace("$", "").replace(",", ""))
        except ValueError:
            raise CSVParseError(f"Row {row_num}: '{rate_raw}' is not a valid rate.")

        qty_raw = row.get("quantity", "1").strip() or "1"
        try:
            quantity = float(qty_raw)
        except ValueError:
            raise CSVParseError(f"Row {row_num}: '{qty_raw}' is not a valid quantity.")

        group_key = row.get("invoice_id", "").strip() or client_email.lower()

        if group_key not in groups:
            due_date = row.get("due_date", "").strip()
            if not due_date:
                due_date = (datetime.utcnow() + timedelta(days=payment_terms_days)).strftime("%Y-%m-%d")
            groups[group_key] = {
                "group_key": group_key,
                "client_name": client_name,
                "client_email": client_email,
                "due_date": due_date,
                "notes": row.get("notes", "").strip(),
                "line_items": [],
                "total": 0.0,
            }
            order.append(group_key)

        amount = round(rate * quantity, 2)
        groups[group_key]["line_items"].append({
            "description": description,
            "rate": rate,
            "quantity": quantity,
            "amount": amount,
        })
        groups[group_key]["total"] = round(groups[group_key]["total"] + amount, 2)

    if not order:
        raise CSVParseError("No valid rows found in the file.")

    return [groups[k] for k in order]
