from datetime import datetime, timezone

from newsdigest.models import AppConfig, Article, ArticleCluster, SourceKind
from newsdigest.ranking import rank_clusters, score_article


def test_interest_match_raises_score() -> None:
    config = AppConfig(interests=["artificial intelligence", "venture capital"])
    relevant = Article(
        id="1",
        source_name="Tech",
        source_kind=SourceKind.RSS,
        title="Artificial intelligence startup raises venture capital round",
        url="https://example.com/a",
        canonical_url="https://example.com/a",
        published_at=datetime.now(timezone.utc),
    )
    irrelevant = relevant.model_copy(update={"id": "2", "title": "Local sports schedule", "url": "https://x.com"})
    assert score_article(relevant, config) > score_article(irrelevant, config)


def test_rank_clusters_orders_by_score() -> None:
    config = AppConfig(interests=["markets"])
    high = Article(
        id="1",
        source_name="Markets",
        source_kind=SourceKind.RSS,
        title="Markets brace for Fed rates decision",
        url="https://example.com/high",
        canonical_url="https://example.com/high",
    )
    low = Article(
        id="2",
        source_name="Other",
        source_kind=SourceKind.RSS,
        title="Gardening tips",
        url="https://example.com/low",
        canonical_url="https://example.com/low",
    )
    ranked = rank_clusters([ArticleCluster(id="low", articles=[low]), ArticleCluster(id="high", articles=[high])], config)
    assert ranked[0].primary.title == high.title

