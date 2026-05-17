from __future__ import annotations

import json
import logging
from typing import Any

import httpx

from newsdigest.models import AppConfig, ArticleCluster, Story, StorySource
from newsdigest.summarization.base import BaseSummarizer
from newsdigest.summarization.extractive import ExtractiveSummarizer

logger = logging.getLogger(__name__)


def _cluster_context(cluster: ArticleCluster) -> str:
    blocks: list[str] = []
    for article in cluster.articles[:5]:
        material = " ".join(part for part in [article.snippet, article.excerpt] if part)
        if len(material) > 1200:
            material = material[:1200].rstrip() + "..."
        blocks.append(
            "\n".join(
                [
                    f"Source: {article.source_name}",
                    f"URL: {article.url}",
                    f"Title: {article.title}",
                    f"Limited access: {article.limited_access}",
                    f"Available material: {material or 'Only title and URL are available.'}",
                ]
            )
        )
    return "\n\n---\n\n".join(blocks)


class OpenAISummarizer(BaseSummarizer):
    def __init__(self, api_key: str | None, model: str) -> None:
        self.api_key = api_key
        self.model = model
        self.fallback = ExtractiveSummarizer()

    async def summarize(self, cluster: ArticleCluster, config: AppConfig) -> Story:
        if not self.api_key:
            return await self.fallback.summarize(cluster, config)

        prompt = {
            "role": "user",
            "content": (
                "Create one polished morning briefing item from the source material below. "
                "Do not invent facts. If material is limited, say so plainly. "
                "Return strict JSON with keys: title, summary, why_it_matters, key_points, topics. "
                f"Keep summary under {config.summarization.max_words_per_story} words.\n\n"
                f"{_cluster_context(cluster)}"
            ),
        }
        try:
            async with httpx.AsyncClient(timeout=45) as client:
                response = await client.post(
                    "https://api.openai.com/v1/responses",
                    headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                    json={
                        "model": self.model,
                        "input": [prompt],
                        "text": {"format": {"type": "json_object"}},
                    },
                )
                response.raise_for_status()
                payload = response.json()
                data = self._extract_json(payload)
        except Exception as exc:  # noqa: BLE001 - fallback is intentional.
            logger.warning("OpenAI summarization failed, falling back to extractive summary: %s", exc)
            return await self.fallback.summarize(cluster, config)

        fallback_story = await self.fallback.summarize(cluster, config)
        return fallback_story.model_copy(
            update={
                "title": str(data.get("title") or fallback_story.title),
                "summary": str(data.get("summary") or fallback_story.summary),
                "why_it_matters": str(data.get("why_it_matters") or fallback_story.why_it_matters),
                "key_points": [str(item) for item in data.get("key_points", fallback_story.key_points)][:4],
                "topics": [str(item) for item in data.get("topics", fallback_story.topics)][:6],
                "sources": [
                    StorySource(
                        name=article.source_name,
                        url=article.url,
                        title=article.title,
                        limited_access=article.limited_access,
                    )
                    for article in cluster.articles[:5]
                ],
            }
        )

    def _extract_json(self, payload: dict[str, Any]) -> dict[str, Any]:
        if "output_text" in payload:
            return json.loads(payload["output_text"])
        for item in payload.get("output", []):
            for content in item.get("content", []):
                if content.get("type") in {"output_text", "text"}:
                    return json.loads(content.get("text", "{}"))
        return {}

