from pathlib import Path

import pytest

from newsdigest.config import RuntimeSettings
from newsdigest.email.base import BaseEmailProvider
from newsdigest.email.console_provider import ConsoleEmailProvider
from newsdigest.models import EmailPayload


class DummyEmailProvider(BaseEmailProvider):
    async def send(self, payload: EmailPayload):
        raise NotImplementedError


@pytest.mark.asyncio
async def test_console_email_provider_writes_preview(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    provider = ConsoleEmailProvider(RuntimeSettings())
    result = await provider.send(EmailPayload(subject="Subject", html="<p>Hello</p>", text="Hello"))

    assert not result.sent
    assert Path("artifacts/latest/console_email.txt").exists()


def test_recipients_accept_comma_and_semicolon_separated_addresses() -> None:
    provider = DummyEmailProvider(
        RuntimeSettings(email_to="one@example.com, two@example.com;three@example.com")
    )
    assert provider.recipients() == ["one@example.com", "two@example.com", "three@example.com"]
