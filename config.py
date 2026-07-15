"""
White-label configuration.
Everything a reseller needs to change lives here — driven by environment
variables so the same codebase can be redeployed per client with zero
code edits, just a different .env file.
"""
import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    # --- Brand identity (shows on the invoice PDF + emails) ---
    COMPANY_NAME = os.getenv("COMPANY_NAME", "Your Company")
    COMPANY_ADDRESS = os.getenv("COMPANY_ADDRESS", "123 Business Ave, Suite 100")
    COMPANY_EMAIL = os.getenv("COMPANY_EMAIL", "billing@yourcompany.com")
    COMPANY_PHONE = os.getenv("COMPANY_PHONE", "")
    LOGO_PATH = os.getenv("LOGO_PATH", "")  # optional path to a PNG/JPG logo
    ACCENT_COLOR = os.getenv("ACCENT_COLOR", "#AD8A56")  # hex, brass by default
    INVOICE_PREFIX = os.getenv("INVOICE_PREFIX", "INV")
    PAYMENT_TERMS_DAYS = int(os.getenv("PAYMENT_TERMS_DAYS", "30"))
    PAYMENT_LINK_BASE = os.getenv("PAYMENT_LINK_BASE", "")  # e.g. https://pay.yourcompany.com/

    # --- Outbound email (SMTP) ---
    SMTP_HOST = os.getenv("SMTP_HOST", "")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER = os.getenv("SMTP_USER", "")
    SMTP_PASS = os.getenv("SMTP_PASS", "")
    SMTP_USE_TLS = os.getenv("SMTP_USE_TLS", "true").lower() == "true"

    # --- App ---
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-key-change-me")
    MAX_UPLOAD_MB = 5


config = Config()
