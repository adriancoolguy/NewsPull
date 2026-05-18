from newsdigest.categorization import group_stories, infer_category
from newsdigest.models import Article, SourceKind, Story


def test_infer_category_from_tags() -> None:
    article = Article(
        id="1",
        source_name="TechCrunch",
        source_kind=SourceKind.RSS,
        title="Startup raises funding for AI chips",
        url="https://example.com/a",
        canonical_url="https://example.com/a",
        tags=["artificial intelligence", "startups"],
    )
    assert infer_category(article) == "AI & Technology"


def test_group_stories_uses_digest_order() -> None:
    stories = [
        Story(id="1", title="Markets", category="Business & Markets", summary="s", why_it_matters="w"),
        Story(id="2", title="AI", category="AI & Technology", summary="s", why_it_matters="w"),
    ]
    groups = group_stories(stories)
    assert groups[0]["category"] == "AI & Technology"
