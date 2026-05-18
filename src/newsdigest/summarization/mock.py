from __future__ import annotations

from newsdigest.canonicalize import stable_id
from newsdigest.models import AppConfig, ArticleCluster, Story, StorySource
from newsdigest.summarization.base import BaseSummarizer


class MockSummarizer(BaseSummarizer):
    async def summarize(self, cluster: ArticleCluster, config: AppConfig) -> Story:
        primary = cluster.primary
        return Story(
            id=stable_id("mock", primary.canonical_url),
            title=primary.title,
            category=primary.category or "Top Briefs",
            summary=f"Mock summary for {primary.title}.",
            why_it_matters="Mock why-it-matters text.",
            background="Mock background.",
            watch_next="Mock watch next.",
            key_points=["Mock key point."],
            topics=cluster.topics,
            sources=[
                StorySource(
                    name=article.source_name,
                    url=article.url,
                    title=article.title,
                    limited_access=article.limited_access,
                )
                for article in cluster.articles[:3]
            ],
            score=cluster.score,
            published_at=primary.published_at,
            limited_access=any(article.limited_access for article in cluster.articles),
        )
