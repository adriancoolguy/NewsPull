from __future__ import annotations

from pathlib import Path

from newsdigest.canonicalize import canonicalize_url, domain_from_url, stable_id
from newsdigest.connectors.base import BaseConnector, FetchContext
from newsdigest.models import Article


class ManualUrlConnector(BaseConnector):
    async def fetch(self, context: FetchContext) -> list[Article]:
        raw_urls: list[str] = []
        raw_urls.extend(self.source.urls)

        manual_path_value = self.source.metadata.get("path") or context.app_config.digest.manual_urls_path
        manual_path = Path(manual_path_value)
        if not manual_path.is_absolute():
            manual_path = context.project_root / manual_path
        if manual_path.exists():
            for line in manual_path.read_text(encoding="utf-8").splitlines():
                stripped = line.strip()
                if stripped and not stripped.startswith("#"):
                    raw_urls.append(stripped)

        articles: list[Article] = []
        for raw_url in raw_urls[: self.source.max_items]:
            url = raw_url.split()[0].strip()
            if not url.startswith(("http://", "https://")):
                continue
            canonical = canonicalize_url(url)
            domain = domain_from_url(canonical)
            articles.append(
                Article(
                    id=stable_id(self.source.name, canonical),
                    source_name=self.source.name,
                    source_kind=self.source.kind,
                    source_url=str(manual_path) if manual_path.exists() else None,
                    title=domain,
                    url=url,
                    canonical_url=canonical,
                    category=self.source.category,
                    tags=self.source.tags,
                    premium=self.source.premium,
                    limited_access=self.source.limited_access_default,
                    source_weight=self.source.weight,
                    metadata={"manual": True},
                )
            )
        return articles
