from __future__ import annotations

from abc import ABC, abstractmethod

from newsdigest.config import RuntimeSettings
from newsdigest.models import EmailPayload, SendResult


class BaseEmailProvider(ABC):
    def __init__(self, settings: RuntimeSettings) -> None:
        self.settings = settings

    @abstractmethod
    async def send(self, payload: EmailPayload) -> SendResult:
        raise NotImplementedError

