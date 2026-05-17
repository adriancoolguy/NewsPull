from __future__ import annotations

from urllib.parse import quote_plus

from newsdigest.connectors.base import FetchContext
from newsdigest.connectors.rss import RSSConnector
from newsdigest.models import Article


class GoogleNewsConnector(RSSConnector):
    async def fetch(self, context: FetchContext) -> list[Article]:
        if not self.source.query:
            return []
        query = quote_plus(self.source.query)
        self.source.url = (
            "https://news.google.com/rss/search?"
            f"q={query}&hl={self.source.language}-{self.source.country}"
            f"&gl={self.source.country}&ceid={self.source.country}:{self.source.language}"
        )
        articles: list[Article] = await super().fetch(context)
        for article in articles:
            article.metadata["google_news_query"] = self.source.query
        return articles

