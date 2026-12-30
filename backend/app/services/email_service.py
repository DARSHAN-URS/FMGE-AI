import logging
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import httpx

from ..config import settings

logger = logging.getLogger(__name__)


def is_email_configured() -> bool:
    """Returns True if either Resend API or complete SMTP settings are present."""
    resend_key = (settings.resend_api_key or os.getenv("RESEND_API_KEY") or "").strip()
    if resend_key:
        return True

    smtp_host = (settings.smtp_host or os.getenv("SMTP_HOST") or "").strip()
    smtp_port = settings.smtp_port or os.getenv("SMTP_PORT")
    smtp_user = (
        settings.smtp_username
        or settings.smtp_user
        or os.getenv("SMTP_USERNAME")
        or os.getenv("SMTP_USER")
        or ""
    ).strip()
    smtp_pass = (settings.smtp_password or os.getenv("SMTP_PASSWORD") or "").strip()
    return bool(smtp_host and smtp_port and smtp_user and smtp_pass)


def send_email(
    to_email: str,
    subject: str,
    html_content: str,
    raise_on_failure: bool = False,
) -> bool:
    """
    Sends a transactional email using Resend API (when configured) or SMTP TLS.
    Never logs or simulates delivery when email providers are unconfigured.
    """
    sender_email = (
        settings.smtp_sender
        or settings.support_email
        or os.getenv("SMTP_SENDER")
        or os.getenv("SUPPORT_EMAIL")
        or "support@auraroutes.com"
    ).strip()

    resend_key = (settings.resend_api_key or os.getenv("RESEND_API_KEY") or "").strip()
    if resend_key:
        try:
            resp = httpx.post(
                "https://api.resend.com/emails",
                headers={
                    "Authorization": f"Bearer {resend_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "from": sender_email,
                    "to": [to_email],
                    "subject": subject,
                    "html": html_content,
                },
                timeout=15.0,
            )
            if resp.status_code in (200, 201, 202):
                logger.info(f"Email delivered via Resend to {to_email}")
                return True
            err_msg = f"Resend API error {resp.status_code}: {resp.text}"
            logger.error(err_msg)
            if raise_on_failure:
                raise RuntimeError(err_msg)
            return False
        except Exception as e:
            logger.error(f"Resend delivery failed for {to_email}: {str(e)}")
            if raise_on_failure:
                raise
            return False

    smtp_host = (settings.smtp_host or os.getenv("SMTP_HOST") or "").strip()
    smtp_port = settings.smtp_port or os.getenv("SMTP_PORT")
    smtp_user = (
        settings.smtp_username
        or settings.smtp_user
        or os.getenv("SMTP_USERNAME")
        or os.getenv("SMTP_USER")
        or ""
    ).strip()
    smtp_pass = (settings.smtp_password or os.getenv("SMTP_PASSWORD") or "").strip()

    if not all([smtp_host, smtp_port, smtp_user, smtp_pass]):
        err_msg = "Email delivery provider (RESEND_API_KEY or SMTP credentials) is not configured on the server."
        logger.error(err_msg)
        if raise_on_failure:
            raise RuntimeError(err_msg)
        return False

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = sender_email
        msg["To"] = to_email
        msg.attach(MIMEText(html_content, "html"))

        port = int(smtp_port)
        server = smtplib.SMTP(smtp_host, port, timeout=15)
        server.ehlo()
        server.starttls()
        server.ehlo()
        server.login(smtp_user, smtp_pass)
        server.sendmail(sender_email, to_email, msg.as_string())
        server.quit()
        logger.info(f"Email delivered via SMTP to {to_email}")
        return True
    except Exception as e:
        logger.error(f"SMTP email delivery failed for {to_email}: {str(e)}")
        if raise_on_failure:
            raise
        return False
