from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from newsdigest.models import AppConfig, SourcesFile


class RuntimeSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", populate_by_name=True)

    email_provider: str | None = Field(default=None, alias="NEWSDIGEST_EMAIL_PROVIDER")
    email_to: str | None = Field(default=None, alias="NEWSDIGEST_EMAIL_TO")
    email_from: str | None = Field(default=None, alias="NEWSDIGEST_EMAIL_FROM")

    smtp_host: str | None = Field(default=None, alias="NEWSDIGEST_SMTP_HOST")
    smtp_port: int = Field(default=587, alias="NEWSDIGEST_SMTP_PORT")
    smtp_username: str | None = Field(default=None, alias="NEWSDIGEST_SMTP_USERNAME")
    smtp_password: str | None = Field(default=None, alias="NEWSDIGEST_SMTP_PASSWORD")
    smtp_starttls: bool = Field(default=True, alias="NEWSDIGEST_SMTP_STARTTLS")

    resend_api_key: str | None = Field(default=None, alias="NEWSDIGEST_RESEND_API_KEY")
    sendgrid_api_key: str | None = Field(default=None, alias="NEWSDIGEST_SENDGRID_API_KEY")

    summarizer_provider: str | None = Field(default=None, alias="NEWSDIGEST_SUMMARIZER_PROVIDER")
    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    openai_model: str | None = Field(default=None, alias="NEWSDIGEST_OPENAI_MODEL")

    imap_host: str | None = Field(default=None, alias="NEWSDIGEST_IMAP_HOST")
    imap_username: str | None = Field(default=None, alias="NEWSDIGEST_IMAP_USERNAME")
    imap_password: str | None = Field(default=None, alias="NEWSDIGEST_IMAP_PASSWORD")
    imap_mailbox: str = Field(default="INBOX", alias="NEWSDIGEST_IMAP_MAILBOX")

    news_api_key: str | None = Field(default=None, alias="NEWSDIGEST_NEWS_API_KEY")

    github_event_name: str | None = Field(default=None, alias="GITHUB_EVENT_NAME")
    log_level: str = Field(default="INFO", alias="NEWSDIGEST_LOG_LEVEL")


def load_runtime_settings(env_file: str | Path | None = ".env") -> RuntimeSettings:
    if env_file:
        load_dotenv(env_file)
    return RuntimeSettings()


def _read_yaml(path: str | Path) -> dict[str, Any]:
    yaml_path = Path(path)
    if not yaml_path.exists():
        raise FileNotFoundError(f"Config file not found: {yaml_path}")
    data = yaml.safe_load(yaml_path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        raise ValueError(f"YAML root must be a mapping: {yaml_path}")
    return data


def load_app_config(path: str | Path = "config.yaml") -> AppConfig:
    data = _read_yaml(path)
    return AppConfig.model_validate(data)


def load_sources(path: str | Path = "sources.yaml") -> SourcesFile:
    data = _read_yaml(path)
    return SourcesFile.model_validate(data)


def apply_environment_overrides(config: AppConfig, settings: RuntimeSettings) -> AppConfig:
    update: dict[str, Any] = {}

    if settings.email_provider:
        update.setdefault("email", {})["provider"] = settings.email_provider
    if settings.summarizer_provider:
        update.setdefault("summarization", {})["provider"] = settings.summarizer_provider
    elif settings.openai_api_key and config.summarization.provider == "extractive":
        update.setdefault("summarization", {})["provider"] = "openai"
    if settings.openai_model:
        update.setdefault("summarization", {})["model"] = settings.openai_model

    if not update:
        return config

    merged = config.model_dump()
    for section, section_values in update.items():
        merged[section].update(section_values)
    return AppConfig.model_validate(merged)


def resolve_project_path(path: str | Path, project_root: str | Path | None = None) -> Path:
    candidate = Path(path)
    if candidate.is_absolute():
        return candidate
    root = Path(project_root or Path.cwd())
    return root / candidate
