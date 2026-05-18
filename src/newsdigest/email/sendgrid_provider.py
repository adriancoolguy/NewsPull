from __future__ import annotations

import base64
import mimetypes
from email.utils import parseaddr
from pathlib import Path

import httpx

from newsdigest.email.base import BaseEmailProvider
from newsdigest.models import EmailPayload, SendResult


class SendGridEmailProvider(BaseEmailProvider):
    async def send(self, payload: EmailPayload) -> SendResult:
        recipients = self.recipients()
        if not (self.settings.sendgrid_api_key and recipients and self.settings.email_from):
            raise ValueError("SendGrid API key, NEWSDIGEST_EMAIL_TO, and NEWSDIGEST_EMAIL_FROM are required.")

        attachments = []
        for path_value in payload.attachments:
            path = Path(path_value)
            if not path.exists():
                continue
            mime_type, _ = mimetypes.guess_type(path.name)
            attachments.append(
                {
                    "content": base64.b64encode(path.read_bytes()).decode(),
                    "type": mime_type or "application/octet-stream",
                    "filename": path.name,
                    "disposition": "attachment",
                }
            )

        from_name, from_email = parseaddr(self.settings.email_from)
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                "https://api.sendgrid.com/v3/mail/send",
                headers={"Authorization": f"Bearer {self.settings.sendgrid_api_key}"},
                json={
                    "personalizations": [{"to": [{"email": recipient} for recipient in recipients]}],
                    "from": {"email": from_email or self.settings.email_from, "name": from_name or "Newsdigest"},
                    "subject": payload.subject,
                    "content": [
                        {"type": "text/plain", "value": payload.text},
                        {"type": "text/html", "value": payload.html},
                    ],
                    "attachments": attachments,
                },
            )
            response.raise_for_status()
        return SendResult(provider="sendgrid", sent=True, message=f"Email sent via SendGrid to {len(recipients)} recipient(s).")
