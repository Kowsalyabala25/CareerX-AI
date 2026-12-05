"""Email delivery helper for CareerX AI password reset links."""
from email.message import EmailMessage
import logging
import smtplib

from app.core.config import get_settings

logger = logging.getLogger(__name__)


def is_smtp_configured() -> bool:
    settings = get_settings()
    return bool(settings.smtp_host.strip() and settings.smtp_user.strip() and settings.smtp_password.strip())


def send_password_reset_email(recipient_email: str, full_name: str, reset_link: str, expire_minutes: int) -> bool:
    """
    Send password reset email via configured SMTP server.
    Returns True if delivered via SMTP, False if SMTP is not configured or delivery fails.
    """
    settings = get_settings()
    if not is_smtp_configured():
        return False

    from_addr = settings.smtp_from_email.strip() or settings.smtp_user.strip()
    msg = EmailMessage()
    msg["Subject"] = "Reset your CareerX AI password"
    msg["From"] = f"CareerX AI <{from_addr}>"
    msg["To"] = recipient_email

    plain_body = (
        f"Hi {full_name},\n\n"
        f"We received a request to reset your CareerX AI password.\n"
        f"Open the link below within {expire_minutes} minutes to choose a new password:\n\n"
        f"{reset_link}\n\n"
        f"If you did not request this change, you can safely ignore this email.\n"
    )
    msg.set_content(plain_body)

    try:
        if settings.smtp_port == 465:
            with smtplib.SMTP_SSL(settings.smtp_host.strip(), settings.smtp_port, timeout=15) as server:
                server.login(settings.smtp_user.strip(), settings.smtp_password)
                server.send_message(msg)
        else:
            with smtplib.SMTP(settings.smtp_host.strip(), settings.smtp_port, timeout=15) as server:
                server.starttls()
                server.login(settings.smtp_user.strip(), settings.smtp_password)
                server.send_message(msg)
        return True
    except Exception as exc:
        logger.warning("SMTP password reset delivery failed: %s", type(exc).__name__)
        return False
