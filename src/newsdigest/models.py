from __future__ import annotations

from datetime import datetime, timezone
from enum import StrEnum
from typing import Any, Literal

from pydantic import AnyHttpUrl, BaseModel, Field, field_validator


class SourceKind(StrEnum):
    RSS = "rss"
    GOOGLE_NEWS = "google_news"
    MANUAL_URLS = "manual_urls"
    NEWSLETTER_EMAIL = "newsletter_email"
    API = "api"


class SourceConfig(BaseModel):
    name: str
    kind: SourceKind
    enabled: bool = True
    url: str | None = None
    urls: list[str] = Field(default_factory=list)
    query: str | None = None
    category: str | None = None
    tags: list[str] = Field(default_factory=list)
    premium: bool = False
    limited_access_default: bool = False
    weight: float = 1.0
    max_items: int = 20
    language: str = "en"
    country: str = "US"
    headers: dict[str, str] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("weight")
    @classmethod
    def positive_weight(cls, value: float) -> float:
        if value <= 0:
            raise ValueError("source weight must be positive")
        return value

    @field_validator("max_items")
    @classmethod
    def positive_max_items(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("max_items must be positive")
        return value


class SourcesFile(BaseModel):
    sources: list[SourceConfig] = Field(default_factory=list)

    @property
    def enabled_sources(self) -> list[SourceConfig]:
        return [source for source in self.sources if source.enabled]


class DigestOptions(BaseModel):
    title: str = "Morning Intelligence Briefing"
    timezone: str = "America/New_York"
    send_hour: int = 6
    target_reading_minutes: int = 20
    max_stories: int = 24
    max_articles_per_source: int = 20
    extraction_limit: int = 80
    output_dir: str = "artifacts/latest"
    storage_path: str = "data/newsdigest.sqlite"
    manual_urls_path: str = "data/manual_urls.txt"
    user_agent: str = "newsdigest/0.1 (+personal morning digest; contact configured owner)"
    request_timeout_seconds: float = 20.0
    lookback_hours: int = 36

    @field_validator("send_hour")
    @classmethod
    def valid_send_hour(cls, value: int) -> int:
        if value < 0 or value > 23:
            raise ValueError("send_hour must be between 0 and 23")
        return value


class EmailOptions(BaseModel):
    provider: Literal["console", "smtp", "resend", "sendgrid"] = "console"
    subject_prefix: str = "Morning Briefing"
    attach_pdf: bool = True
    attach_html: bool = True


class SummarizationOptions(BaseModel):
    provider: Literal["extractive", "openai", "mock"] = "extractive"
    model: str = "gpt-4.1-mini"
    fallback_provider: Literal["extractive", "mock"] = "extractive"
    max_words_per_story: int = 260


class RankingOptions(BaseModel):
    recency_weight: float = 1.5
    source_weight: float = 1.0
    relevance_weight: float = 2.0
    cluster_weight: float = 1.2
    analysis_bonus: float = 0.8
    market_bonus: float = 0.5
    science_bonus: float = 0.4
    culture_bonus: float = 0.4


class AppConfig(BaseModel):
    digest: DigestOptions = Field(default_factory=DigestOptions)
    email: EmailOptions = Field(default_factory=EmailOptions)
    summarization: SummarizationOptions = Field(default_factory=SummarizationOptions)
    ranking: RankingOptions = Field(default_factory=RankingOptions)
    interests: list[str] = Field(default_factory=list)
    negative_keywords: list[str] = Field(default_factory=list)


class Article(BaseModel):
    id: str
    source_name: str
    source_kind: SourceKind
    source_url: str | None = None
    title: str
    url: str
    canonical_url: str
    published_at: datetime | None = None
    author: str | None = None
    snippet: str | None = None
    text: str | None = None
    excerpt: str | None = None
    image_url: str | None = None
    category: str | None = None
    tags: list[str] = Field(default_factory=list)
    premium: bool = False
    limited_access: bool = False
    source_weight: float = 1.0
    score: float = 0.0
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("published_at")
    @classmethod
    def ensure_published_at_is_aware(cls, value: datetime | None) -> datetime | None:
        if value and value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value


class StorySource(BaseModel):
    name: str
    url: str
    title: str
    limited_access: bool = False


class Story(BaseModel):
    id: str
    title: str
    category: str = "Top Briefs"
    summary: str
    why_it_matters: str
    background: str | None = None
    watch_next: str | None = None
    key_points: list[str] = Field(default_factory=list)
    topics: list[str] = Field(default_factory=list)
    sources: list[StorySource] = Field(default_factory=list)
    score: float = 0.0
    published_at: datetime | None = None
    limited_access: bool = False
    read_minutes: int = 1


class ArticleCluster(BaseModel):
    id: str
    articles: list[Article] = Field(default_factory=list)
    score: float = 0.0
    topics: list[str] = Field(default_factory=list)

    @property
    def primary(self) -> Article:
        fallback = datetime.min.replace(tzinfo=datetime.now().astimezone().tzinfo)
        return sorted(
            self.articles,
            key=lambda article: (article.score, article.published_at or fallback),
            reverse=True,
        )[0]


class DigestResult(BaseModel):
    generated_at: datetime
    title: str
    stories: list[Story]
    article_count: int
    source_count: int
    html_path: str
    text_path: str
    pdf_path: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class EmailPayload(BaseModel):
    subject: str
    html: str
    text: str
    attachments: list[str] = Field(default_factory=list)


class SendResult(BaseModel):
    provider: str
    sent: bool
    message: str
    provider_id: str | None = None
