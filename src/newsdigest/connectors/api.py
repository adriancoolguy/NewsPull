from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from newsdigest.canonicalize import canonicalize_url, stable_id
from newsdigest.connectors.base import BaseConnector, FetchContext
from newsdigest.env_expand import expand_env_mapping, expand_env_value
from newsdigest.models import Article


def _pick(item: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        if key in item and item[key]:
            return item[key]
    return None


class ApiConnector(BaseConnector):
    async def fetch(self, context: FetchContext) -> list[Article]:
        if not self.source.url:
            return []
        response = await context.client.get(
            expand_env_value(self.source.url),
            headers=expand_env_mapping(self.source.headers),
            follow_redirects=True,
        )
        response.raise_for_status()
        payload = response.json()
        items = payload
        for segment in str(self.source.metadata.get("items_path", "")).split("."):
            if not segment:
                continue
            if isinstance(items, dict):
                items = items.get(segment, [])
        if not isinstance(items, list):
            return []

        articles: list[Article] = []
        for item in items[: self.source.max_items]:
            if not isinstance(item, dict):
                continue
            raw_url = _pick(item, "url", "link", "web_url")
            title = _pick(item, "title", "headline", "name")
            if not raw_url or not title:
                continue
            canonical = canonicalize_url(str(raw_url))
            published = _pick(item, "published_at", "published", "date")
            published_at = None
            if published:
                try:
                    published_at = datetime.fromisoformat(str(published).replace("Z", "+00:00")).astimezone(
                        timezone.utc
                    )
                except ValueError:
                    published_at = None
            articles.append(
                Article(
                    id=stable_id(self.source.name, canonical, str(title)),
                    source_name=self.source.name,
                    source_kind=self.source.kind,
                    source_url=self.source.url,
                    title=str(title),
                    url=str(raw_url),
                    canonical_url=canonical,
                    published_at=published_at,
                    author=_pick(item, "author", "byline"),
                    snippet=_pick(item, "summary", "description", "abstract"),
                    category=self.source.category,
                    tags=self.source.tags,
                    premium=self.source.premium,
                    limited_access=self.source.limited_access_default,
                    source_weight=self.source.weight,
                    metadata={"api_item": item},
                )
            )
        return articles
