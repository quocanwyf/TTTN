import logging
import smtplib
import ssl
from email.message import EmailMessage
from urllib.parse import urlencode

from app.core.config import settings

logger = logging.getLogger(__name__)


class PasswordResetEmailSender:
    @property
    def configured(self) -> bool:
        return bool(
            settings.smtp_enabled
            and settings.smtp_host
            and settings.smtp_username
            and settings.smtp_password
            and settings.smtp_from_email
        )

    def send(self, recipient: str, token: str) -> bool:
        if not self.configured:
            return False

        reset_url = f"{settings.password_reset_base_url}?{urlencode({'token': token})}"
        message = EmailMessage()
        message["Subject"] = "Dat lai mat khau he thong kiem soat ra vao"
        message["From"] = settings.smtp_from_email
        message["To"] = recipient
        message.set_content(
            "He thong da nhan yeu cau dat lai mat khau.\n\n"
            f"Mo lien ket sau trong {settings.password_reset_expire_minutes} phut:\n"
            f"{reset_url}\n\n"
            "Neu ban khong gui yeu cau nay, hay bo qua email."
        )

        try:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as client:
                if settings.smtp_use_tls:
                    client.starttls(context=ssl.create_default_context())
                client.login(settings.smtp_username, settings.smtp_password)
                client.send_message(message)
            return True
        except Exception:
            logger.exception("Password reset email delivery failed for configured SMTP recipient")
            return False


password_reset_email_sender = PasswordResetEmailSender()
