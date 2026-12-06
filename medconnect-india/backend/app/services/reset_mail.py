import smtplib
import ssl
from email.message import EmailMessage

from app.core.config import settings
from app.core.logging import logger


def send_reset_code(recipient: str, code: str) -> None:
    message = EmailMessage()
    message["Subject"] = "Reset your AAROGEN password"
    message["From"] = settings.SMTP_FROM
    message["To"] = recipient
    message.set_content(f"Enter this code on the AAROGEN password reset page within one hour.\n\n{code}\n")
    try:
        with smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10,
                              context=ssl.create_default_context()) as mail:
            if settings.SMTP_USERNAME:
                mail.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            mail.send_message(message)
    except (OSError, smtplib.SMTPException):
        logger.error("Password reset email delivery failed")
