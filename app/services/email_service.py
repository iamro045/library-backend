import os
import smtplib
from datetime import datetime, timezone
from email.message import EmailMessage

from app.models.collections import email_notifications_collection


def send_email(
    to_email: str,
    subject: str,
    body: str,
    notification_type: str,
    reference_id: str | None = None,
    html_body: str | None = None,
) -> bool:
    """Send a notification with a plain-text fallback and optional HTML version."""
    now = datetime.now(timezone.utc)
    record = {
        "notification_type": notification_type,
        "to_email": to_email,
        "subject": subject,
        "reference_id": reference_id,
        "status": "failed",
        "created_at": now,
    }

    smtp_email = os.getenv("SMTP_EMAIL")
    smtp_password = os.getenv("SMTP_PASSWORD")
    smtp_server = os.getenv("SMTP_SERVER", "smtp.gmail.com")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))

    if not to_email:
        record["error"] = "Recipient email is missing"
        email_notifications_collection.insert_one(record)
        return False

    if not smtp_email or not smtp_password:
        record["error"] = "SMTP credentials are not configured"
        email_notifications_collection.insert_one(record)
        return False

    message = EmailMessage()
    message["From"] = smtp_email
    message["To"] = to_email
    message["Subject"] = subject
    message.set_content(body)
    if html_body:
        message.add_alternative(html_body, subtype="html")

    try:
        with smtplib.SMTP(smtp_server, smtp_port, timeout=20) as server:
            server.starttls()
            server.login(smtp_email, smtp_password)
            server.send_message(message)
        record["status"] = "sent"
        record["sent_at"] = datetime.now(timezone.utc)
        email_notifications_collection.insert_one(record)
        return True
    except Exception as error:
        record["error"] = str(error)[:500]
        record["failed_at"] = datetime.now(timezone.utc)
        email_notifications_collection.insert_one(record)
        print(f"Email notification failed ({notification_type}): {error}")
        return False


def send_test_email() -> bool:
    """Send a configuration test to the configured sender mailbox."""
    sender = os.getenv("SMTP_EMAIL")
    if not sender:
        return False
    return send_email(
        sender,
        "LibraDesk email configuration test",
        "Your LibraDesk Gmail SMTP configuration is working.",
        "smtp_test",
    )
