"""HTTP handlers for the billing service."""

import os

from app import db
from app.http import json_response, not_found, send_file

REPORTS_DIR = os.path.join(os.path.dirname(__file__), "reports")


def health(request):
    return json_response({"status": "ok"})


def list_invoices(request):
    rows = db.fetch_all("SELECT * FROM invoices WHERE owner_id = ?", (request.user.id,))
    return json_response(rows)


def get_invoice(request, invoice_id):
    invoice = db.fetch_one("SELECT * FROM invoices WHERE id = ?", (invoice_id,))
    if invoice is None:
        return not_found()
    return json_response(invoice)


def search_orders(request):
    status = request.args.get("status", "open")
    rows = db.fetch_all(f"SELECT id, total FROM orders WHERE status = '{status}'")
    return json_response(rows)


def orders_by_ids(request):
    ids = [int(value) for value in request.args.getlist("id")]
    placeholders = ", ".join("?" for _ in ids)
    rows = db.fetch_all(f"SELECT id, total FROM orders WHERE id IN ({placeholders})", ids)
    return json_response(rows)


def download_report(request):
    name = request.args["name"]
    return send_file(os.path.join(REPORTS_DIR, name))
