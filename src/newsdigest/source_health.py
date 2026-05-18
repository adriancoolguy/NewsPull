from __future__ import annotations

from dataclasses import dataclass

import httpx

from newsdigest.env_expand import expand_env_mapping, expand_env_value
from newsdigest.models import SourceConfig, SourceKind


@dataclass(frozen=True, slots=True)
class SourceHealth:
    name: str
    ok: bool
    message: str


async def check_source_health(client: httpx.AsyncClient, source: SourceConfig) -> SourceHealth:
    if not source.enabled:
        return SourceHealth(source.name, True, "disabled")
    if source.kind in {SourceKind.MANUAL_URLS, SourceKind.NEWSLETTER_EMAIL}:
        return SourceHealth(source.name, True, "local or configured source")
    if not source.url and not source.query:
        return SourceHealth(source.name, False, "missing url or query")
    if source.kind == SourceKind.GOOGLE_NEWS:
        return SourceHealth(source.name, True, "google news query configured")
    try:
        response = await client.get(expand_env_value(source.url), headers=expand_env_mapping(source.headers), follow_redirects=True)
        if response.status_code >= 400:
            return SourceHealth(source.name, False, f"HTTP {response.status_code}")
        return SourceHealth(source.name, True, f"HTTP {response.status_code}")
    except Exception as exc:  # noqa: BLE001
        return SourceHealth(source.name, False, str(exc))
