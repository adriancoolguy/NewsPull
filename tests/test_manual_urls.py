from pathlib import Path

import httpx
import pytest

from newsdigest.config import RuntimeSettings
from newsdigest.connectors.base import FetchContext
from newsdigest.connectors.manual_urls import ManualUrlConnector
from newsdigest.models import AppConfig, SourceConfig, SourceKind


@pytest.mark.asyncio
async def test_manual_url_connector_reads_file(tmp_path: Path) -> None:
    manual = tmp_path / "manual_urls.txt"
    manual.write_text("# comment\nhttps://example.com/story?utm_campaign=x\n", encoding="utf-8")
    config = AppConfig()
    source = SourceConfig(
        name="Manual",
        kind=SourceKind.MANUAL_URLS,
        metadata={"path": str(manual)},
    )
    async with httpx.AsyncClient() as client:
        context = FetchContext(client=client, app_config=config, runtime=RuntimeSettings(), project_root=tmp_path)
        articles = await ManualUrlConnector(source).fetch(context)

    assert len(articles) == 1
    assert articles[0].canonical_url == "https://example.com/story"

