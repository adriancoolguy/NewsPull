from pathlib import Path

from newsdigest.config import apply_environment_overrides, load_app_config, load_sources
from newsdigest.config import RuntimeSettings


def test_load_example_config() -> None:
    config = load_app_config(Path("config.example.yaml"))
    assert config.digest.timezone == "America/New_York"
    assert "artificial intelligence" in config.interests


def test_load_example_sources() -> None:
    sources = load_sources(Path("sources.example.yaml"))
    assert len(sources.enabled_sources) > 5
    assert any(source.premium for source in sources.sources)


def test_environment_overrides() -> None:
    config = load_app_config(Path("config.example.yaml"))
    settings = RuntimeSettings(email_provider="console", summarizer_provider="mock", openai_model="test-model")
    updated = apply_environment_overrides(config, settings)
    assert updated.email.provider == "console"
    assert updated.summarization.provider == "mock"
    assert updated.summarization.model == "test-model"


def test_openai_key_auto_enables_openai_provider() -> None:
    config = load_app_config(Path("config.example.yaml"))
    settings = RuntimeSettings(openai_api_key="sk-test")
    updated = apply_environment_overrides(config, settings)
    assert updated.summarization.provider == "openai"
