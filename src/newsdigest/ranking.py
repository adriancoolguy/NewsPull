from __future__ import annotations

import math
from datetime import datetime, timezone

from newsdigest.canonicalize import normalize_text_key
from newsdigest.models import AppConfig, Article, ArticleCluster

ANALYSIS_TERMS = {
    "analysis",
    "essay",
    "profile",
    "deep dive",
    "investigation",
    "explainer",
    "interview",
    "opinion",
}
MARKET_TERMS = {"markets", "stocks", "bond", "inflation", "fed", "earnings", "rates", "ipo", "funding"}
SCIENCE_TERMS = {"science", "study", "research", "climate", "health", "medicine", "space", "energy"}
CULTURE_TERMS = {"film", "tv", "hollywood", "media", "music", "streaming", "culture", "entertainment"}
IMPORTANCE_TERMS = {
    "war",
    "election",
    "court",
    "supreme",
    "ai",
    "chip",
    "security",
    "merger",
    "acquisition",
    "bank",
    "crisis",
    "breakthrough",
    "regulation",
    "sanctions",
}


def _article_text_for_score(article: Article) -> str:
    return normalize_text_key(
        " ".join(
            [
                article.title,
                article.snippet or "",
                article.excerpt or "",
                " ".join(article.tags),
                article.source_name,
            ]
        )
    )


def _term_matches(haystack: str, terms: list[str] | set[str]) -> int:
    return sum(1 for term in terms if normalize_text_key(term) in haystack)


def _recency_score(article: Article, now: datetime) -> float:
    if not article.published_at:
        return 0.35
    age_hours = max((now - article.published_at.astimezone(timezone.utc)).total_seconds() / 3600, 0)
    return math.exp(-age_hours / 36)


def score_article(article: Article, config: AppConfig, now: datetime | None = None) -> float:
    now = now or datetime.now(timezone.utc)
    text = _article_text_for_score(article)
    ranking = config.ranking
    score = 0.0
    score += ranking.source_weight * article.source_weight
    score += ranking.recency_weight * _recency_score(article, now)
    score += ranking.relevance_weight * min(_term_matches(text, config.interests), 4)
    score += 0.4 * _term_matches(text, IMPORTANCE_TERMS)
    score += ranking.analysis_bonus if _term_matches(text, ANALYSIS_TERMS) else 0
    score += ranking.market_bonus if _term_matches(text, MARKET_TERMS) else 0
    score += ranking.science_bonus if _term_matches(text, SCIENCE_TERMS) else 0
    score += ranking.culture_bonus if _term_matches(text, CULTURE_TERMS) else 0
    score -= 1.5 * _term_matches(text, config.negative_keywords)
    return round(max(score, 0.0), 3)


def rank_clusters(clusters: list[ArticleCluster], config: AppConfig, now: datetime | None = None) -> list[ArticleCluster]:
    now = now or datetime.now(timezone.utc)
    for cluster in clusters:
        for article in cluster.articles:
            article.score = score_article(article, config, now)
        source_diversity = len({article.source_name for article in cluster.articles})
        cluster.score = max(article.score for article in cluster.articles)
        cluster.score += config.ranking.cluster_weight * math.log1p(max(source_diversity - 1, 0))
        cluster.topics = _cluster_topics(cluster, config)
    return sorted(clusters, key=lambda item: item.score, reverse=True)


def _cluster_topics(cluster: ArticleCluster, config: AppConfig) -> list[str]:
    text = normalize_text_key(" ".join(article.title + " " + (article.snippet or "") for article in cluster.articles))
    topics = [interest for interest in config.interests if normalize_text_key(interest) in text]
    for article in cluster.articles:
        topics.extend(article.tags)
    seen: set[str] = set()
    ordered: list[str] = []
    for topic in topics:
        lowered = topic.lower()
        if lowered not in seen:
            seen.add(lowered)
            ordered.append(topic)
    return ordered[:6]

