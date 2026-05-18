from __future__ import annotations

from abc import ABC, abstractmethod
import re

from newsdigest.config import RuntimeSettings
from newsdigest.models import EmailPayload, SendResult


class BaseEmailProvider(ABC):
    def __init__(self, settings: RuntimeSettings) -> None:
        self.settings = settings

    def recipients(self) -> list[str]:
        if not self.settings.email_to:
            return []
        return [part.strip() for part in re.split(r"[;,]", self.settings.email_to) if part.strip()]

    @abstractmethod
    async def send(self, payload: EmailPayload) -> SendResult:
        raise NotImplementedError
