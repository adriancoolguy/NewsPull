from pathlib import Path

import httpx
import pytest

from newsdigest.config import RuntimeSettings
from newsdigest.connectors.base import FetchContext
from newsdigest.connectors.rss import RSSConnector
from newsdigest.models import AppConfig, SourceConfig, SourceKind


@pytest.mark.asyncio
async def test_rss_connector_parses_feed() -> None:
    feed = """<?xml version="1.0"?>
    <rss version="2.0"><channel><title>Test Feed</title>
      <item>
        <title>AI startup raises new fund</title>
        <link>https://example.com/story?utm_source=x</link>
        <description>Useful summary text.</description>
        <pubDate>Sun, 17 May 2026 10:00:00 GMT</pubDate>
      </item>
    </channel></rss>"""

    transport = httpx.MockTransport(lambda request: httpx.Response(200, content=feed.encode()))
    async with httpx.AsyncClient(transport=transport) as client:
        source = SourceConfig(name="Test", kind=SourceKind.RSS, url="https://example.com/feed")
        context = FetchContext(client=client, app_config=AppConfig(), runtime=RuntimeSettings(), project_root=Path.cwd())
        articles = await RSSConnector(source).fetch(context)

    assert len(articles) == 1
    assert articles[0].title == "AI startup raises new fund"
    assert articles[0].canonical_url == "https://example.com/story"

