from __future__ import annotations

import asyncio
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx

from newsdigest.config import RuntimeSettings, resolve_project_path
from newsdigest.connectors import CONNECTORS, FetchContext
from newsdigest.categorization import order_stories
from newsdigest.dedupe import cluster_articles, dedupe_articles
from newsdigest.email.console_provider import ConsoleEmailProvider
from newsdigest.email.resend_provider import ResendEmailProvider
from newsdigest.email.sendgrid_provider import SendGridEmailProvider
from newsdigest.email.smtp_provider import SMTPEmailProvider
from newsdigest.extraction import clean_text, enrich_article
from newsdigest.models import AppConfig, Article, DigestResult, EmailPayload, SendResult, SourcesFile, Story
from newsdigest.ranking import rank_clusters, score_article
from newsdigest.rendering import render_digest_html, render_email_html, render_email_text, render_pdf
from newsdigest.storage import save_run
from newsdigest.summarization.extractive import ExtractiveSummarizer
from newsdigest.summarization.mock import MockSummarizer
from newsdigest.summarization.openai_provider import OpenAISummarizer

logger = logging.getLogger(__name__)


def _summarizer(config: AppConfig, runtime: RuntimeSettings):
    if config.summarization.provider == "mock":
        return MockSummarizer()
    if config.summarization.provider == "openai":
        return OpenAISummarizer(runtime.openai_api_key, config.summarization.model)
    return ExtractiveSummarizer()


def _email_provider(config: AppConfig, runtime: RuntimeSettings):
    if config.email.provider == "smtp":
        return SMTPEmailProvider(runtime)
    if config.email.provider == "resend":
        return ResendEmailProvider(runtime)
    if config.email.provider == "sendgrid":
        return SendGridEmailProvider(runtime)
    return ConsoleEmailProvider(runtime)


async def _fetch_all_sources(
    config: AppConfig,
    sources_file: SourcesFile,
    runtime: RuntimeSettings,
    project_root: Path,
) -> tuple[list[Article], list[str]]:
    timeout = httpx.Timeout(config.digest.request_timeout_seconds)
    errors: list[str] = []
    async with httpx.AsyncClient(timeout=timeout, headers={"User-Agent": config.digest.user_agent}) as client:
        context = FetchContext(client=client, app_config=config, runtime=runtime, project_root=project_root)
        tasks = []
        for source in sources_file.enabled_sources:
            connector_type = CONNECTORS[source.kind]
            tasks.append((source.name, connector_type(source).fetch(context)))

        results = await asyncio.gather(*(task for _, task in tasks), return_exceptions=True)

    articles: list[Article] = []
    for (source_name, _), result in zip(tasks, results, strict=False):
        if isinstance(result, Exception):
            logger.warning("Source failed: %s: %s", source_name, result)
            errors.append(f"{source_name}: {result}")
            continue
        articles.extend(result[: config.digest.max_articles_per_source])
    return articles, errors


async def _enrich_articles(config: AppConfig, articles: list[Article]) -> list[Article]:
    now = datetime.now(timezone.utc)
    for article in articles:
        article.score = score_article(article, config, now)
        article.snippet = clean_text(article.snippet, 900)

    selected = sorted(articles, key=lambda item: item.score, reverse=True)[: config.digest.extraction_limit]
    selected_ids = {article.id for article in selected}
    semaphore = asyncio.Semaphore(6)

    async with httpx.AsyncClient(timeout=httpx.Timeout(config.digest.request_timeout_seconds)) as client:
        async def enrich_with_limit(article: Article) -> Article:
            async with semaphore:
                return await enrich_article(client, article, config.digest.user_agent)

        enriched = await asyncio.gather(*(enrich_with_limit(article) for article in selected))

    enriched_by_id = {article.id: article for article in enriched}
    return [enriched_by_id.get(article.id, article) if article.id in selected_ids else article for article in articles]


async def _summarize_stories(config: AppConfig, runtime: RuntimeSettings, clusters) -> list[Story]:
    summarizer = _summarizer(config, runtime)
    semaphore = asyncio.Semaphore(3 if config.summarization.provider == "openai" else 8)
    logger.info("Using %s summarizer.", config.summarization.provider)

    async def summarize_with_limit(cluster) -> Story:
        async with semaphore:
            return await summarizer.summarize(cluster, config)

    return await asyncio.gather(*(summarize_with_limit(cluster) for cluster in clusters))


def _artifact_metadata(stories: list[Story], source_count: int, errors: list[str]) -> dict[str, object]:
    reading_minutes = max(1, sum(story.read_minutes for story in stories))
    return {
        "reading_minutes": reading_minutes,
        "source_count": source_count,
        "errors": errors,
        "limited_access_count": sum(1 for story in stories if story.limited_access),
    }


async def run_pipeline(
    *,
    config: AppConfig,
    sources_file: SourcesFile,
    runtime: RuntimeSettings,
    project_root: Path,
    send: bool = True,
    output_dir_override: Path | None = None,
) -> tuple[DigestResult, SendResult | None]:
    generated_at = datetime.now(timezone.utc).astimezone(ZoneInfo(config.digest.timezone))
    output_dir = output_dir_override or resolve_project_path(config.digest.output_dir, project_root)
    output_dir.mkdir(parents=True, exist_ok=True)

    articles, errors = await _fetch_all_sources(config, sources_file, runtime, project_root)
    if not articles:
        errors.append("No articles were fetched from configured sources.")

    articles = dedupe_articles(articles)
    articles = await _enrich_articles(config, articles) if articles else []
    articles = dedupe_articles(articles)
    clusters = cluster_articles(articles)
    ranked_clusters = rank_clusters(clusters, config)[: config.digest.max_stories]
    stories = await _summarize_stories(config, runtime, ranked_clusters) if ranked_clusters else []
    stories = order_stories(stories)

    metadata = _artifact_metadata(stories, len(sources_file.enabled_sources), errors)
    metadata["summarizer_provider"] = config.summarization.provider
    html, html_path = render_digest_html(
        title=config.digest.title,
        stories=stories,
        generated_at=generated_at,
        output_dir=output_dir,
        metadata=metadata,
    )
    email_html = render_email_html(title=config.digest.title, stories=stories, generated_at=generated_at)
    email_text = render_email_text(title=config.digest.title, stories=stories, generated_at=generated_at)
    text_path = output_dir / "digest.txt"
    text_path.write_text(email_text, encoding="utf-8")
    pdf_path = render_pdf(html=html, stories=stories, output_dir=output_dir)

    metadata_path = output_dir / "metadata.json"
    metadata_path.write_text(json.dumps(metadata, indent=2, default=str), encoding="utf-8")

    result = DigestResult(
        generated_at=generated_at,
        title=config.digest.title,
        stories=stories,
        article_count=len(articles),
        source_count=len(sources_file.enabled_sources),
        html_path=str(html_path),
        text_path=str(text_path),
        pdf_path=str(pdf_path) if pdf_path else None,
        metadata=metadata,
    )

    storage_path = resolve_project_path(config.digest.storage_path, project_root)
    save_run(storage_path, result, articles, stories)

    send_result = None
    if send:
        attachments: list[str] = []
        if config.email.attach_html:
            attachments.append(str(html_path))
        if config.email.attach_pdf and pdf_path:
            attachments.append(str(pdf_path))
        payload = EmailPayload(
            subject=f"{config.email.subject_prefix}: {generated_at:%A, %B %d}",
            html=email_html,
            text=email_text,
            attachments=attachments,
        )
        send_result = await _email_provider(config, runtime).send(payload)

    return result, send_result
