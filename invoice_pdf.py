"""
Generates a real, print-ready invoice PDF for a single invoice record.
"""
import os
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor, black, white
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader

PAGE_W, PAGE_H = LETTER
MARGIN = 0.75 * inch

INK = HexColor("#0B1220")
CHARCOAL = HexColor("#23262B")
MUTED = HexColor("#6B7280")
LINE = HexColor("#DEDACC")
PAPER = HexColor("#F7F6F1")


def generate_invoice_pdf(invoice, config, output_path):
    """
    invoice: dict with keys id, invoice_number, client_name, client_email,
             due_date, issue_date, notes, line_items, total
    config:  Config object (branding)
    output_path: where to write the PDF
    """
    accent = HexColor(config.ACCENT_COLOR)
    c = canvas.Canvas(output_path, pagesize=LETTER)

    # ---- header band ----
    c.setFillColor(INK)
    c.rect(0, PAGE_H - 1.7 * inch, PAGE_W, 1.7 * inch, stroke=0, fill=1)

    # logo or company name, top-left
    logo_drawn = False
    if config.LOGO_PATH and os.path.exists(config.LOGO_PATH):
        try:
            img = ImageReader(config.LOGO_PATH)
            iw, ih = img.getSize()
            max_h = 0.55 * inch
            scale = max_h / ih
            c.drawImage(img, MARGIN, PAGE_H - 1.15 * inch, width=iw * scale, height=ih * scale,
                        mask='auto')
            logo_drawn = True
        except Exception:
            logo_drawn = False

    if not logo_drawn:
        c.setFillColor(white)
        c.setFont("Helvetica-Bold", 16)
        c.drawString(MARGIN, PAGE_H - 1.0 * inch, config.COMPANY_NAME)

    c.setFillColor(HexColor("#B7BECC"))
    c.setFont("Helvetica", 8.5)
    addr_line = config.COMPANY_ADDRESS
    contact_line = " · ".join(filter(None, [config.COMPANY_EMAIL, config.COMPANY_PHONE]))
    c.drawString(MARGIN, PAGE_H - 1.32 * inch, addr_line)
    c.drawString(MARGIN, PAGE_H - 1.46 * inch, contact_line)

    # invoice number, top-right
    c.setFillColor(white)
    c.setFont("Times-Roman", 20)
    c.drawRightString(PAGE_W - MARGIN, PAGE_H - 1.0 * inch, "Invoice")
    c.setFont("Courier", 10)
    c.setFillColor(HexColor("#B7BECC"))
    c.drawRightString(PAGE_W - MARGIN, PAGE_H - 1.22 * inch, invoice["invoice_number"])

    # accent rule under header
    c.setFillColor(accent)
    c.rect(0, PAGE_H - 1.7 * inch - 3, PAGE_W, 3, stroke=0, fill=1)

    y = PAGE_H - 1.7 * inch - 0.55 * inch

    # ---- bill-to / meta block ----
    c.setFillColor(MUTED)
    c.setFont("Helvetica-Bold", 8)
    c.drawString(MARGIN, y, "BILL TO")
    c.setFont("Helvetica", 8)
    c.drawRightString(PAGE_W - MARGIN - 1.6 * inch, y, "ISSUED")
    c.drawRightString(PAGE_W - MARGIN, y, "DUE")

    y -= 0.2 * inch
    c.setFillColor(CHARCOAL)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(MARGIN, y, invoice["client_name"])
    c.setFont("Courier", 9)
    c.setFillColor(CHARCOAL)
    c.drawRightString(PAGE_W - MARGIN - 1.6 * inch, y, invoice["issue_date"])
    c.drawRightString(PAGE_W - MARGIN, y, invoice["due_date"])

    y -= 0.18 * inch
    c.setFillColor(MUTED)
    c.setFont("Helvetica", 9)
    c.drawString(MARGIN, y, invoice["client_email"])

    y -= 0.45 * inch

    # ---- line items table header ----
    c.setStrokeColor(LINE)
    c.setLineWidth(1)
    c.line(MARGIN, y, PAGE_W - MARGIN, y)
    y -= 0.22 * inch
    c.setFont("Helvetica-Bold", 8)
    c.setFillColor(MUTED)
    c.drawString(MARGIN, y, "DESCRIPTION")
    c.drawRightString(PAGE_W - MARGIN - 2.3 * inch, y, "RATE")
    c.drawRightString(PAGE_W - MARGIN - 1.2 * inch, y, "QTY")
    c.drawRightString(PAGE_W - MARGIN, y, "AMOUNT")
    y -= 0.12 * inch
    c.setStrokeColor(LINE)
    c.line(MARGIN, y, PAGE_W - MARGIN, y)
    y -= 0.28 * inch

    c.setFont("Helvetica", 10)
    for item in invoice["line_items"]:
        if y < 1.8 * inch:
            c.showPage()
            y = PAGE_H - MARGIN

        c.setFillColor(CHARCOAL)
        c.drawString(MARGIN, y, item["description"][:70])
        c.setFont("Courier", 9.5)
        c.drawRightString(PAGE_W - MARGIN - 2.3 * inch, y, f"${item['rate']:,.2f}")
        c.drawRightString(PAGE_W - MARGIN - 1.2 * inch, y, f"{item['quantity']:g}")
        c.setFont("Helvetica-Bold", 10)
        c.drawRightString(PAGE_W - MARGIN, y, f"${item['amount']:,.2f}")
        c.setFont("Helvetica", 10)
        y -= 0.06 * inch
        c.setStrokeColor(HexColor("#EEECE3"))
        c.line(MARGIN, y, PAGE_W - MARGIN, y)
        y -= 0.26 * inch

    y -= 0.1 * inch
    c.setStrokeColor(CHARCOAL)
    c.setLineWidth(1.2)
    c.line(PAGE_W - MARGIN - 2.3 * inch, y, PAGE_W - MARGIN, y)
    y -= 0.34 * inch

    c.setFont("Helvetica", 9)
    c.setFillColor(MUTED)
    c.drawRightString(PAGE_W - MARGIN - 1.2 * inch, y, "TOTAL DUE")
    c.setFont("Times-Bold", 18)
    c.setFillColor(CHARCOAL)
    c.drawRightString(PAGE_W - MARGIN, y, f"${invoice['total']:,.2f}")

    if invoice.get("notes"):
        y -= 0.5 * inch
        c.setFont("Helvetica-Oblique", 8.5)
        c.setFillColor(MUTED)
        c.drawString(MARGIN, y, f"Note: {invoice['notes'][:110]}")

    if config.PAYMENT_LINK_BASE:
        y -= 0.3 * inch
        c.setFont("Helvetica", 8.5)
        c.setFillColor(accent)
        link = f"{config.PAYMENT_LINK_BASE.rstrip('/')}/{invoice['invoice_number']}"
        c.drawString(MARGIN, y, f"Pay online: {link}")

    # ---- footer ----
    c.setFont("Courier", 7.5)
    c.setFillColor(HexColor("#9AA3AF"))
    c.drawCentredString(PAGE_W / 2, 0.55 * inch,
                         f"{config.COMPANY_NAME} · Generated by Ledgerline")

    c.save()
    return output_path
