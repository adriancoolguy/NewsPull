from __future__ import annotations

import itertools
import re

from newsdigest.canonicalize import normalize_text_key, stable_id
from newsdigest.models import Article, ArticleCluster

STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "for",
    "from",
    "how",
    "in",
    "is",
    "it",
    "new",
    "of",
    "on",
    "or",
    "that",
    "the",
    "this",
    "to",
    "with",
}


def _tokens(value: str) -> set[str]:
    normalized = normalize_text_key(value)
    return {_stem(token) for token in re.split(r"\s+", normalized) if len(token) > 2 and token not in STOPWORDS}


def _stem(token: str) -> str:
    for suffix in ("ing", "ers", "ed", "es", "s"):
        if token.endswith(suffix) and len(token) > len(suffix) + 3:
            return token[: -len(suffix)]
    return token


def title_similarity(left: str, right: str) -> float:
    left_tokens = _tokens(left)
    right_tokens = _tokens(right)
    if not left_tokens or not right_tokens:
        return 0.0
    return len(left_tokens & right_tokens) / len(left_tokens | right_tokens)


def dedupe_articles(articles: list[Article]) -> list[Article]:
    seen: dict[str, Article] = {}
    for article in articles:
        existing = seen.get(article.canonical_url)
        if not existing:
            seen[article.canonical_url] = article
            continue
        if len(article.text or article.snippet or "") > len(existing.text or existing.snippet or ""):
            article.metadata["duplicates"] = existing.metadata.get("duplicates", []) + [existing.url]
            seen[article.canonical_url] = article
        else:
            existing.metadata.setdefault("duplicates", []).append(article.url)
    return list(seen.values())


def cluster_articles(articles: list[Article], threshold: float = 0.62) -> list[ArticleCluster]:
    clusters: list[ArticleCluster] = []
    for article in sorted(articles, key=lambda item: item.published_at is None):
        matched: ArticleCluster | None = None
        for cluster in clusters:
            primary = cluster.primary
            if article.canonical_url == primary.canonical_url or title_similarity(article.title, primary.title) >= threshold:
                matched = cluster
                break
        if matched:
            matched.articles.append(article)
        else:
            clusters.append(ArticleCluster(id=stable_id(article.canonical_url, article.title), articles=[article]))

    for cluster in clusters:
        tag_sets = [set(article.tags) for article in cluster.articles if article.tags]
        cluster.topics = sorted(set(itertools.chain.from_iterable(tag_sets)))
    return clusters
