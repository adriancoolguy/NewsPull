from __future__ import annotations

from pathlib import Path

from newsdigest.email.base import BaseEmailProvider
from newsdigest.models import EmailPayload, SendResult


class ConsoleEmailProvider(BaseEmailProvider):
    async def send(self, payload: EmailPayload) -> SendResult:
        outbox = Path("artifacts/latest/console_email.txt")
        outbox.parent.mkdir(parents=True, exist_ok=True)
        outbox.write_text(
            "\n".join(
                [
                    f"Subject: {payload.subject}",
                    "",
                    payload.text,
                    "",
                    f"Attachments: {', '.join(payload.attachments)}",
                ]
            ),
            encoding="utf-8",
        )
        return SendResult(provider="console", sent=False, message=f"Wrote console preview to {outbox}")

