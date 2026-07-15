import os
import uuid
from datetime import datetime

from flask import Flask, request, jsonify, send_from_directory, render_template

from config import config
from csv_parser import parse_csv, CSVParseError
from invoice_pdf import generate_invoice_pdf
from emailer import send_invoice_email, EmailNotConfigured, EmailSendError
import storage

BASE_DIR = os.path.dirname(__file__)
PDF_DIR = os.path.join(BASE_DIR, "generated_invoices")
os.makedirs(PDF_DIR, exist_ok=True)

app = Flask(__name__)
app.config["SECRET_KEY"] = config.SECRET_KEY
app.config["MAX_CONTENT_LENGTH"] = config.MAX_UPLOAD_MB * 1024 * 1024


@app.route("/")
def index():
    return render_template("index.html", company_name=config.COMPANY_NAME)


@app.route("/api/config")
def api_config():
    """Lets the frontend show which parts of the pipeline are live vs need setup."""
    return jsonify({
        "company_name": config.COMPANY_NAME,
        "accent_color": config.ACCENT_COLOR,
        "email_configured": bool(config.SMTP_HOST and config.SMTP_USER and config.SMTP_PASS),
    })


@app.route("/api/upload", methods=["POST"])
def api_upload():
    """Step 1 — parse the uploaded CSV into grouped invoice previews."""
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded."}), 400
    file = request.files["file"]
    if not file.filename:
        return jsonify({"error": "No file selected."}), 400
    if not file.filename.lower().endswith(".csv"):
        return jsonify({"error": "Please upload a .csv file."}), 400

    try:
        groups = parse_csv(file.read(), payment_terms_days=config.PAYMENT_TERMS_DAYS)
    except CSVParseError as e:
        return jsonify({"error": str(e)}), 400

    return jsonify({"invoices": groups, "count": len(groups)})


@app.route("/api/generate", methods=["POST"])
def api_generate():
    """Step 2 + 3 — turn parsed groups into real invoice records + real PDFs."""
    payload = request.get_json(force=True)
    groups = payload.get("invoices", [])
    if not groups:
        return jsonify({"error": "No invoice data provided."}), 400

    created = []
    for group in groups:
        invoice_id = uuid.uuid4().hex[:12]
        invoice_number = storage.next_invoice_number(config.INVOICE_PREFIX)
        issue_date = datetime.utcnow().strftime("%Y-%m-%d")

        record = {
            "id": invoice_id,
            "invoice_number": invoice_number,
            "client_name": group["client_name"],
            "client_email": group["client_email"],
            "issue_date": issue_date,
            "due_date": group["due_date"],
            "notes": group.get("notes", ""),
            "line_items": group["line_items"],
            "total": group["total"],
            "status": "generated",
            "created_at": datetime.utcnow().isoformat(),
            "pdf_filename": f"{invoice_number}.pdf",
        }

        pdf_path = os.path.join(PDF_DIR, record["pdf_filename"])
        generate_invoice_pdf(record, config, pdf_path)

        storage.save_invoice(record)
        created.append(record)

    return jsonify({"invoices": created})


@app.route("/api/download/<invoice_id>")
def api_download(invoice_id):
    """Step 3 — serve the real, previously generated PDF."""
    record = storage.get_invoice(invoice_id)
    if not record:
        return jsonify({"error": "Invoice not found."}), 404
    return send_from_directory(PDF_DIR, record["pdf_filename"], as_attachment=True,
                                download_name=record["pdf_filename"])


@app.route("/api/send/<invoice_id>", methods=["POST"])
def api_send(invoice_id):
    """Step 4 — actually email the invoice with the PDF attached."""
    record = storage.get_invoice(invoice_id)
    if not record:
        return jsonify({"error": "Invoice not found."}), 404

    pdf_path = os.path.join(PDF_DIR, record["pdf_filename"])
    if not os.path.exists(pdf_path):
        return jsonify({"error": "PDF missing — regenerate this invoice."}), 400

    try:
        send_invoice_email(record, pdf_path, config)
    except EmailNotConfigured as e:
        return jsonify({"error": str(e), "code": "not_configured"}), 400
    except EmailSendError as e:
        return jsonify({"error": f"Send failed: {e}", "code": "send_failed"}), 502

    storage.update_invoice(invoice_id, status="sent", sent_at=datetime.utcnow().isoformat())
    return jsonify({"status": "sent", "invoice_id": invoice_id})


@app.route("/api/invoices")
def api_invoices():
    return jsonify({"invoices": storage.list_invoices()})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"\n  Ledgerline running for: {config.COMPANY_NAME}")
    print(f"  Email sending configured: {bool(config.SMTP_HOST and config.SMTP_USER and config.SMTP_PASS)}")
    print(f"  Open http://localhost:{port}\n")
    app.run(host="0.0.0.0", port=port, debug=True)
