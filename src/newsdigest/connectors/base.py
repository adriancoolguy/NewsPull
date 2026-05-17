from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import httpx

from newsdigest.config import RuntimeSettings
from newsdigest.models import AppConfig, Article, SourceConfig


@dataclass(slots=True)
class FetchContext:
    client: httpx.AsyncClient
    app_config: AppConfig
    runtime: RuntimeSettings
    project_root: Path


class BaseConnector:
    def __init__(self, source: SourceConfig) -> None:
        self.source = source

    async def fetch(self, context: FetchContext) -> list[Article]:
        raise NotImplementedError

