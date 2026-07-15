# Ledgerline — white-label invoicing pipeline

A real, working version of the pipeline: **CSV upload → generated invoice → real PDF → real email send.**
No mock states — every button in the UI hits a real backend route.

## What's actually real here

- **Upload** — parses a real CSV, groups rows into invoices per client
- **Generate** — creates a real PDF per invoice with `reportlab`, saved to `generated_invoices/`
- **Download** — serves the actual PDF file from disk
- **Email** — sends the actual email with the PDF attached over SMTP, once you add credentials

The only thing you must supply per deployment is an SMTP login (5 minutes) and, optionally, a logo.

## 1. Install

```bash
cd ledgerline-app
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## 2. Configure your brand

```bash
cp .env.example .env
```

Open `.env` and fill in:
- `COMPANY_NAME`, `COMPANY_ADDRESS`, `COMPANY_EMAIL`, `COMPANY_PHONE`
- `ACCENT_COLOR` — hex color used on the PDF header rule
- `LOGO_PATH` — optional path to a PNG/JPG, drawn top-left on every invoice
- `INVOICE_PREFIX` — e.g. `INV`, or a client's own prefix like `MC`

This one file is the entire white-label surface. To deploy for a second client,
copy the folder, drop in a new `.env` and (optionally) a new logo — nothing else changes.

## 3. Turn on real email sending

Any SMTP provider works. Fastest options:

**Gmail** (good for a demo or small volume)
1. Turn on 2-Step Verification on the Google account
2. Create an **App Password** at myaccount.google.com/apppasswords
3. In `.env`:
   ```
   SMTP_HOST=smtp.gmail.com
   SMTP_PORT=587
   SMTP_USER=youraddress@gmail.com
   SMTP_PASS=the-16-char-app-password
   ```

**A transactional provider** (better for real client volume — Postmark, SES, Resend, SendGrid all issue SMTP credentials in their dashboard). Same three fields, different host.

Until `.env` has SMTP credentials, the "Email customer" button will return a clear
"not configured yet" message instead of failing silently — the rest of the pipeline
(upload, generate, download) works with zero configuration.

## 4. Run it

```bash
python app.py
```

Open **http://localhost:5000**. Use the "download a sample file" link on the upload
screen to try the full pipeline in under a minute with no setup.

## 5. CSV format your clients will actually upload

Required columns: `client_name`, `client_email`, `description`, `rate`
Optional: `quantity` (defaults to 1), `due_date` (defaults to issue date + `PAYMENT_TERMS_DAYS`),
`invoice_id` (group multiple rows into one invoice explicitly), `notes`

Rows with the same `client_email` (or same `invoice_id`, if you use it) are combined
into a single invoice as separate line items automatically.

## 6. Putting this in front of a client

- Data lives in `data/invoices.json` (invoice numbering + records) and `generated_invoices/` (PDFs) — both are plain files, easy to back up or inspect.
- To host it (rather than run locally), it deploys as-is to Render, Railway, Fly.io, or any box that runs Python — `app.py` is a standard Flask app, no exotic dependencies.
- Swap `storage.py` for a real database later without touching any route — every call in it is already a clean get/save function.
- The `/api/config` route reports whether email is live, which the UI uses to show a "not configured" badge — useful when demoing to a prospect before they've handed you SMTP credentials.

## File map

```
app.py            Flask routes (upload / generate / download / send)
config.py         All white-label + SMTP settings, loaded from .env
csv_parser.py      CSV → grouped invoice records
invoice_pdf.py      Real PDF generation (reportlab)
emailer.py           Real SMTP sending with PDF attachment
storage.py            JSON-file persistence + invoice numbering
templates/index.html   The UI
static/style.css        Brand styling
static/app.js             Wires the UI to the real API
static/sample_clients.csv Try-it-now sample data
```
