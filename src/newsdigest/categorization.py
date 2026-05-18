from __future__ import annotations

from newsdigest.canonicalize import normalize_text_key
from newsdigest.models import Article, Story

CATEGORY_ORDER = [
    "AI & Technology",
    "Business & Markets",
    "World & Politics",
    "Science, Health & Climate",
    "Culture, Media & Entertainment",
    "Essays & Newsletters",
    "Premium & Limited Access",
    "Top Briefs",
]

TERM_CATEGORIES: list[tuple[str, set[str]]] = [
    (
        "AI & Technology",
        {
            "ai",
            "artificial intelligence",
            "technology",
            "tech",
            "software",
            "chip",
            "chips",
            "semiconductor",
            "openai",
            "startup",
            "startups",
            "cybersecurity",
        },
    ),
    (
        "Business & Markets",
        {
            "business",
            "markets",
            "market",
            "stocks",
            "finance",
            "venture capital",
            "funding",
            "ipo",
            "earnings",
            "fed",
            "inflation",
            "rates",
            "wall street",
        },
    ),
    (
        "World & Politics",
        {
            "geopolitics",
            "world",
            "politics",
            "election",
            "policy",
            "war",
            "ukraine",
            "china",
            "iran",
            "russia",
            "trump",
            "congress",
            "court",
        },
    ),
    (
        "Science, Health & Climate",
        {
            "science",
            "health",
            "climate",
            "medicine",
            "cancer",
            "energy",
            "space",
            "biology",
            "research",
            "environment",
        },
    ),
    (
        "Culture, Media & Entertainment",
        {
            "culture",
            "entertainment",
            "media",
            "hollywood",
            "film",
            "tv",
            "streaming",
            "music",
            "variety",
            "movie",
        },
    ),
    (
        "Essays & Newsletters",
        {
            "essay",
            "essays",
            "analysis",
            "newsletter",
            "substack",
            "opinion",
            "profile",
            "interview",
            "deep dive",
        },
    ),
]


def infer_category(article: Article) -> str:
    text = normalize_text_key(
        " ".join(
            [
                article.title,
                article.snippet or "",
                article.excerpt or "",
                article.category or "",
                " ".join(article.tags),
                article.source_name,
            ]
        )
    )
    for category, terms in TERM_CATEGORIES:
        if any(normalize_text_key(term) in text for term in terms):
            return category
    if article.limited_access or article.premium:
        return "Premium & Limited Access"
    return "Top Briefs"


def order_stories(stories: list[Story]) -> list[Story]:
    order = {category: index for index, category in enumerate(CATEGORY_ORDER)}
    return sorted(stories, key=lambda story: (order.get(story.category, len(order)), -story.score))


def group_stories(stories: list[Story]) -> list[dict[str, object]]:
    grouped: dict[str, list[Story]] = {}
    for story in order_stories(stories):
        grouped.setdefault(story.category, []).append(story)
    return [{"category": category, "stories": grouped[category]} for category in CATEGORY_ORDER if category in grouped]
