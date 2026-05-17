from __future__ import annotations

import logging
import re
from html import unescape

import httpx
import trafilatura
from bs4 import BeautifulSoup
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from newsdigest.canonicalize import canonicalize_url, domain_from_url
from newsdigest.models import Article

logger = logging.getLogger(__name__)


def clean_text(value: str | None, max_chars: int | None = None) -> str | None:
    if not value:
        return None
    soup = BeautifulSoup(value, "html.parser")
    text = soup.get_text(" ")
    text = unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    if max_chars and len(text) > max_chars:
        return text[: max_chars - 1].rstrip() + "..."
    return text


def _metadata_from_html(html: str) -> tuple[str | None, str | None, str | None]:
    soup = BeautifulSoup(html, "html.parser")
    title = None
    if soup.title and soup.title.string:
        title = soup.title.string.strip()

    description = None
    image = None
    for tag in soup.find_all("meta"):
        name = (tag.get("name") or tag.get("property") or "").lower()
        content = tag.get("content")
        if not content:
            continue
        if name in {"description", "og:description", "twitter:description"} and not description:
            description = content.strip()
        if name in {"og:image", "twitter:image"} and not image:
            image = content.strip()

    return clean_text(title, 300), clean_text(description, 700), image


def _fallback_article_text(html: str) -> str | None:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "svg", "form", "nav", "footer", "header"]):
        tag.decompose()
    paragraphs = [clean_text(str(paragraph)) for paragraph in soup.find_all("p")]
    paragraphs = [paragraph for paragraph in paragraphs if paragraph and len(paragraph.split()) >= 8]
    if not paragraphs:
        return None
    return "\n\n".join(paragraphs[:30])


@retry(
    retry=retry_if_exception_type((httpx.TimeoutException, httpx.TransportError)),
    wait=wait_exponential(multiplier=1, min=1, max=8),
    stop=stop_after_attempt(3),
    reraise=True,
)
async def fetch_public_html(client: httpx.AsyncClient, url: str, user_agent: str) -> str:
    response = await client.get(url, headers={"User-Agent": user_agent}, follow_redirects=True)
    response.raise_for_status()
    content_type = response.headers.get("content-type", "")
    if "text/html" not in content_type and "application/xhtml" not in content_type:
        raise ValueError(f"Unsupported content type for extraction: {content_type}")
    return response.text


async def enrich_article(client: httpx.AsyncClient, article: Article, user_agent: str) -> Article:
    if article.limited_access:
        article.snippet = clean_text(article.snippet, 900)
        article.excerpt = article.snippet
        return article

    try:
        html = await fetch_public_html(client, article.url, user_agent)
    except Exception as exc:  # noqa: BLE001 - network extraction should be non-fatal.
        logger.info("Could not fetch public article %s: %s", article.url, exc)
        article.limited_access = True
        article.snippet = clean_text(article.snippet, 900)
        article.excerpt = article.snippet
        return article

    title, description, image = _metadata_from_html(html)
    extracted = trafilatura.extract(
        html,
        include_comments=False,
        include_tables=False,
        no_fallback=False,
        favor_precision=True,
        url=article.url,
    )
    text = clean_text(extracted) or clean_text(_fallback_article_text(html))
    article.title = article.title if article.title and article.title != domain_from_url(article.canonical_url) else title or article.title
    article.snippet = clean_text(article.snippet, 900) or description
    article.text = text
    article.excerpt = clean_text(text or article.snippet, 1200)
    article.image_url = image
    article.canonical_url = canonicalize_url(article.canonical_url or article.url)
    return article

