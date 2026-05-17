from __future__ import annotations

import re
from datetime import datetime

from newsdigest.canonicalize import stable_id
from newsdigest.models import AppConfig, Article, ArticleCluster, Story, StorySource
from newsdigest.summarization.base import BaseSummarizer


def split_sentences(text: str) -> list[str]:
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    candidates = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", text)
    return [candidate.strip() for candidate in candidates if len(candidate.split()) >= 5]


def _article_material(article: Article) -> str:
    return " ".join(part for part in [article.snippet, article.excerpt, article.text] if part)


def _best_sentences(cluster: ArticleCluster, max_sentences: int = 4) -> list[str]:
    primary = cluster.primary
    seen: set[str] = set()
    selected: list[str] = []
    for article in [primary, *[item for item in cluster.articles if item.id != primary.id]]:
        for sentence in split_sentences(_article_material(article)):
            key = sentence.lower()[:90]
            if key in seen:
                continue
            seen.add(key)
            selected.append(sentence)
            if len(selected) >= max_sentences:
                return selected
    return selected


def _source_list(cluster: ArticleCluster) -> list[StorySource]:
    sources: list[StorySource] = []
    seen_urls: set[str] = set()
    for article in sorted(cluster.articles, key=lambda item: item.score, reverse=True):
        if article.canonical_url in seen_urls:
            continue
        seen_urls.add(article.canonical_url)
        sources.append(
            StorySource(
                name=article.source_name,
                url=article.url,
                title=article.title,
                limited_access=article.limited_access,
            )
        )
    return sources[:5]


class ExtractiveSummarizer(BaseSummarizer):
    async def summarize(self, cluster: ArticleCluster, config: AppConfig) -> Story:
        primary = cluster.primary
        sentences = _best_sentences(cluster)
        if sentences:
            summary = " ".join(sentences[:3])
        elif primary.snippet:
            summary = primary.snippet
        else:
            summary = "Available public metadata is limited; use the source link for the full story."

        if len(summary.split()) > config.summarization.max_words_per_story:
            words = summary.split()[: config.summarization.max_words_per_story]
            summary = " ".join(words).rstrip(" ,;:") + "."

        limited_count = sum(1 for article in cluster.articles if article.limited_access)
        if limited_count == len(cluster.articles):
            why = "The available material is limited to public metadata or newsletter snippets, so treat this as a pointer to the original source."
        elif len(cluster.articles) > 1:
            why = "Multiple sources surfaced related coverage, which raises the signal that this story belongs in the morning briefing."
        else:
            why = "This matches the configured interest profile and was ranked highly by recency, source weight, and topic relevance."

        key_points = sentences[3:6]
        if not key_points:
            key_points = [summary]

        published_values = [article.published_at for article in cluster.articles if article.published_at]
        published_at = max(published_values) if published_values else None

        return Story(
            id=stable_id(primary.canonical_url, primary.title, str(cluster.score)),
            title=primary.title,
            summary=summary,
            why_it_matters=why,
            key_points=key_points[:3],
            topics=cluster.topics,
            sources=_source_list(cluster),
            score=cluster.score,
            published_at=published_at,
            limited_access=limited_count > 0,
            read_minutes=max(1, round((len(summary.split()) + sum(len(point.split()) for point in key_points)) / 220)),
        )

