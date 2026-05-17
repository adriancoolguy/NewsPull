from newsdigest.models import SourceConfig, SourceKind


def test_source_config_accepts_google_news() -> None:
    source = SourceConfig(name="AI News", kind=SourceKind.GOOGLE_NEWS, query="artificial intelligence")
    assert source.kind == SourceKind.GOOGLE_NEWS
    assert source.enabled


def test_source_weight_must_be_positive() -> None:
    try:
        SourceConfig(name="Bad", kind=SourceKind.RSS, url="https://example.com/feed", weight=0)
    except ValueError as exc:
        assert "source weight" in str(exc)
    else:
        raise AssertionError("Expected validation error")

