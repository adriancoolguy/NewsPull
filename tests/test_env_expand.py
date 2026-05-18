from newsdigest.env_expand import expand_env_mapping, expand_env_value


def test_expand_env_value(monkeypatch) -> None:
    monkeypatch.setenv("NEWSDIGEST_NEWS_API_KEY", "secret-token")
    assert expand_env_value("Bearer ${NEWSDIGEST_NEWS_API_KEY}") == "Bearer secret-token"


def test_expand_env_mapping(monkeypatch) -> None:
    monkeypatch.setenv("NEWSDIGEST_NEWS_API_KEY", "secret-token")
    headers = expand_env_mapping({"Authorization": "Bearer ${NEWSDIGEST_NEWS_API_KEY}"})
    assert headers["Authorization"] == "Bearer secret-token"
