import pytest

from newsdigest.models import AppConfig, Article, ArticleCluster, SourceKind
from newsdigest.summarization.extractive import ExtractiveSummarizer


@pytest.mark.asyncio
async def test_extractive_summary_uses_available_material() -> None:
    article = Article(
        id="1",
        source_name="Test",
        source_kind=SourceKind.RSS,
        title="AI regulation advances",
        url="https://example.com/a",
        canonical_url="https://example.com/a",
        snippet="Lawmakers advanced a new artificial intelligence bill. The bill would require safety reporting.",
        tags=["artificial intelligence"],
    )
    story = await ExtractiveSummarizer().summarize(ArticleCluster(id="c", articles=[article]), AppConfig())
    assert "artificial intelligence" in story.summary
    assert story.sources[0].url == "https://example.com/a"

