from __future__ import annotations

import asyncio
import mimetypes
import smtplib
from email.message import EmailMessage
from pathlib import Path

from newsdigest.email.base import BaseEmailProvider
from newsdigest.models import EmailPayload, SendResult


class SMTPEmailProvider(BaseEmailProvider):
    async def send(self, payload: EmailPayload) -> SendResult:
        return await asyncio.to_thread(self._send_sync, payload)

    def _send_sync(self, payload: EmailPayload) -> SendResult:
        recipients = self.recipients()
        if not (recipients and self.settings.email_from):
            raise ValueError("NEWSDIGEST_EMAIL_TO and NEWSDIGEST_EMAIL_FROM are required.")
        if not (self.settings.smtp_host and self.settings.smtp_username and self.settings.smtp_password):
            raise ValueError("SMTP host, username, and password are required.")

        message = EmailMessage()
        message["Subject"] = payload.subject
        message["From"] = self.settings.email_from
        message["To"] = ", ".join(recipients)
        message.set_content(payload.text)
        message.add_alternative(payload.html, subtype="html")

        for attachment in payload.attachments:
            path = Path(attachment)
            if not path.exists():
                continue
            mime_type, _ = mimetypes.guess_type(path.name)
            maintype, subtype = (mime_type or "application/octet-stream").split("/", 1)
            message.add_attachment(path.read_bytes(), maintype=maintype, subtype=subtype, filename=path.name)

        with smtplib.SMTP(self.settings.smtp_host, self.settings.smtp_port, timeout=30) as smtp:
            if self.settings.smtp_starttls:
                smtp.starttls()
            smtp.login(self.settings.smtp_username, self.settings.smtp_password)
            smtp.send_message(message, to_addrs=recipients)
        return SendResult(provider="smtp", sent=True, message=f"Email sent via SMTP to {len(recipients)} recipient(s).")
