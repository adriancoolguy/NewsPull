from newsdigest.dedupe import cluster_articles, dedupe_articles, title_similarity
from newsdigest.models import Article, SourceKind


def article(title: str, url: str) -> Article:
    return Article(
        id=url,
        source_name="Test",
        source_kind=SourceKind.RSS,
        title=title,
        url=url,
        canonical_url=url,
    )


def test_dedupe_articles_by_canonical_url() -> None:
    articles = [article("One", "https://example.com/a"), article("Duplicate", "https://example.com/a")]
    assert len(dedupe_articles(articles)) == 1


def test_title_similarity_clusters_related_stories() -> None:
    score = title_similarity("OpenAI releases new AI model for developers", "New AI model released by OpenAI")
    assert score > 0.45
    clusters = cluster_articles(
        [
            article("OpenAI releases new AI model for developers", "https://example.com/a"),
            article("New AI model released by OpenAI", "https://example.org/b"),
        ],
        threshold=0.45,
    )
    assert len(clusters) == 1

