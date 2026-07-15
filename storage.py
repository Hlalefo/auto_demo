"""
Minimal JSON-file persistence. No database setup required — good enough
for a white-label deployment doing dozens to low-thousands of invoices.
Swap this module for a real DB later without touching the routes, since
every function here is a plain get/save call.
"""
import json
import os
import threading
from datetime import datetime

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
DB_PATH = os.path.join(DATA_DIR, "invoices.json")
_lock = threading.Lock()


def _ensure_db():
    os.makedirs(DATA_DIR, exist_ok=True)
    if not os.path.exists(DB_PATH):
        with open(DB_PATH, "w") as f:
            json.dump({"sequence": 0, "invoices": {}}, f)


def _read():
    _ensure_db()
    with open(DB_PATH, "r") as f:
        return json.load(f)


def _write(data):
    with open(DB_PATH, "w") as f:
        json.dump(data, f, indent=2)


def next_invoice_number(prefix):
    with _lock:
        data = _read()
        data["sequence"] += 1
        seq = data["sequence"]
        _write(data)
    year = datetime.utcnow().year
    return f"{prefix}-{year}-{seq:04d}"


def save_invoice(record):
    with _lock:
        data = _read()
        data["invoices"][record["id"]] = record
        _write(data)


def get_invoice(invoice_id):
    data = _read()
    return data["invoices"].get(invoice_id)


def list_invoices():
    data = _read()
    return sorted(data["invoices"].values(), key=lambda r: r["created_at"], reverse=True)


def update_invoice(invoice_id, **fields):
    with _lock:
        data = _read()
        if invoice_id in data["invoices"]:
            data["invoices"][invoice_id].update(fields)
            _write(data)
            return data["invoices"][invoice_id]
    return None
