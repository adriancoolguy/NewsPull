from __future__ import annotations

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any

import feedparser

from newsdigest.canonicalize import canonicalize_url, stable_id
from newsdigest.connectors.base import BaseConnector, FetchContext
from newsdigest.env_expand import expand_env_mapping, expand_env_value
from newsdigest.models import Article


def _entry_date(entry: Any) -> datetime | None:
    for key in ("published", "updated", "created"):
        value = getattr(entry, key, None) or entry.get(key)
        if value:
            try:
                parsed = parsedate_to_datetime(value)
                if parsed.tzinfo is None:
                    parsed = parsed.replace(tzinfo=timezone.utc)
                return parsed.astimezone(timezone.utc)
            except (TypeError, ValueError, AttributeError):
                continue
    struct_value = getattr(entry, "published_parsed", None) or entry.get("published_parsed")
    if struct_value:
        return datetime(*struct_value[:6], tzinfo=timezone.utc)
    return None


def _entry_text(entry: Any) -> str | None:
    for key in ("summary", "description"):
        value = getattr(entry, key, None) or entry.get(key)
        if value:
            return str(value)
    content = getattr(entry, "content", None) or entry.get("content")
    if content and isinstance(content, list):
        first = content[0]
        if isinstance(first, dict):
            return str(first.get("value") or "")
    return None


class RSSConnector(BaseConnector):
    async def fetch(self, context: FetchContext) -> list[Article]:
        if not self.source.url:
            return []

        response = await context.client.get(
            expand_env_value(self.source.url),
            headers=expand_env_mapping(self.source.headers),
            follow_redirects=True,
        )
        response.raise_for_status()
        feed = feedparser.parse(response.content)
        articles: list[Article] = []

        for entry in feed.entries[: self.source.max_items]:
            raw_url = getattr(entry, "link", None) or entry.get("link")
            title = getattr(entry, "title", None) or entry.get("title")
            if not raw_url or not title:
                continue
            canonical = canonicalize_url(str(raw_url))
            article = Article(
                id=stable_id(self.source.name, canonical, str(title)),
                source_name=self.source.name,
                source_kind=self.source.kind,
                source_url=self.source.url,
                title=str(title).strip(),
                url=str(raw_url),
                canonical_url=canonical,
                published_at=_entry_date(entry),
                author=getattr(entry, "author", None) or entry.get("author"),
                snippet=_entry_text(entry),
                category=self.source.category,
                tags=list({*(self.source.tags or []), *(tag.get("term", "") for tag in entry.get("tags", []))}),
                premium=self.source.premium,
                limited_access=self.source.limited_access_default,
                source_weight=self.source.weight,
                metadata={"feed_title": getattr(feed.feed, "title", None)},
            )
            articles.append(article)

        return articles
