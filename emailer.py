"""
Sends the invoice email with the PDF attached over real SMTP.
Works with Gmail (app password), Outlook, SES SMTP, Postmark, Resend's
SMTP bridge, or any standard SMTP provider — just fill in .env.
"""
import smtplib
import os
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication


class EmailNotConfigured(Exception):
    pass


class EmailSendError(Exception):
    pass


def send_invoice_email(invoice, pdf_path, config):
    if not (config.SMTP_HOST and config.SMTP_USER and config.SMTP_PASS):
        raise EmailNotConfigured(
            "SMTP isn't configured yet. Add SMTP_HOST, SMTP_USER, and SMTP_PASS to .env "
            "to enable real sending — see README."
        )

    subject = f"Invoice {invoice['invoice_number']} — ${invoice['total']:,.2f} due {invoice['due_date']}"
    body = (
        f"Hi {invoice['client_name']},\n\n"
        f"Your invoice {invoice['invoice_number']} for ${invoice['total']:,.2f} is attached, "
        f"due {invoice['due_date']}.\n\n"
    )
    if config.PAYMENT_LINK_BASE:
        body += f"Pay online: {config.PAYMENT_LINK_BASE.rstrip('/')}/{invoice['invoice_number']}\n\n"
    body += f"Thanks,\n{config.COMPANY_NAME}"

    msg = MIMEMultipart()
    msg["From"] = f"{config.COMPANY_NAME} <{config.SMTP_USER}>"
    msg["To"] = invoice["client_email"]
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))

    with open(pdf_path, "rb") as f:
        part = MIMEApplication(f.read(), _subtype="pdf")
        part.add_header(
            "Content-Disposition", "attachment",
            filename=os.path.basename(pdf_path)
        )
        msg.attach(part)

    try:
        # SMTP_PORT 465 is the conventional implicit-SSL port; everything else
        # (587, 25, custom test ports) uses plain SMTP, optionally upgraded
        # with STARTTLS when SMTP_USE_TLS is set.
        if config.SMTP_PORT == 465:
            server = smtplib.SMTP_SSL(config.SMTP_HOST, config.SMTP_PORT, timeout=20)
        else:
            server = smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=20)
            if config.SMTP_USE_TLS:
                server.starttls()
        server.login(config.SMTP_USER, config.SMTP_PASS)
        server.sendmail(config.SMTP_USER, [invoice["client_email"]], msg.as_string())
        server.quit()
    except Exception as e:
        raise EmailSendError(str(e))

    return True
