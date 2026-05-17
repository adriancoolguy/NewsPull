from __future__ import annotations

from abc import ABC, abstractmethod

from newsdigest.models import AppConfig, ArticleCluster, Story


class BaseSummarizer(ABC):
    @abstractmethod
    async def summarize(self, cluster: ArticleCluster, config: AppConfig) -> Story:
        raise NotImplementedError

