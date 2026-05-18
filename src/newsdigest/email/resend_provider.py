from __future__ import annotations

import base64
from pathlib import Path

import httpx

from newsdigest.email.base import BaseEmailProvider
from newsdigest.models import EmailPayload, SendResult


class ResendEmailProvider(BaseEmailProvider):
    async def send(self, payload: EmailPayload) -> SendResult:
        recipients = self.recipients()
        if not (self.settings.resend_api_key and recipients and self.settings.email_from):
            raise ValueError("Resend API key, NEWSDIGEST_EMAIL_TO, and NEWSDIGEST_EMAIL_FROM are required.")
        attachments = []
        for path_value in payload.attachments:
            path = Path(path_value)
            if path.exists():
                attachments.append({"filename": path.name, "content": base64.b64encode(path.read_bytes()).decode()})

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                "https://api.resend.com/emails",
                headers={"Authorization": f"Bearer {self.settings.resend_api_key}"},
                json={
                    "from": self.settings.email_from,
                    "to": recipients,
                    "subject": payload.subject,
                    "html": payload.html,
                    "text": payload.text,
                    "attachments": attachments,
                },
            )
            response.raise_for_status()
            data = response.json()
        return SendResult(provider="resend", sent=True, message=f"Email sent via Resend to {len(recipients)} recipient(s).", provider_id=data.get("id"))
