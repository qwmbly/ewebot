import logging
import smtplib
from email.mime.text import MIMEText
from config import SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS, NOTIFY_FROM, NOTIFY_TO

log = logging.getLogger(__name__)


def send_error_email(subject, body):
    """Send an error notification email via MXRoute SMTP."""
    msg = MIMEText(body, "plain")
    msg["Subject"] = f"[EwePhoria Bot] {subject}"
    msg["From"] = NOTIFY_FROM
    msg["To"] = NOTIFY_TO

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASS)
            server.send_message(msg)
        log.info(f"Error notification sent: {subject}")
    except Exception as e:
        log.error(f"Failed to send notification email: {e}")
