from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from newsdigest.models import Article, DigestResult, Story


def init_storage(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as conn:
        conn.execute(
            """
            create table if not exists runs (
                id integer primary key autoincrement,
                generated_at text not null,
                title text not null,
                article_count integer not null,
                source_count integer not null,
                html_path text,
                pdf_path text,
                metadata_json text not null
            )
            """
        )
        conn.execute(
            """
            create table if not exists articles (
                run_id integer not null,
                article_id text not null,
                source_name text not null,
                title text not null,
                url text not null,
                canonical_url text not null,
                limited_access integer not null,
                score real not null,
                metadata_json text not null
            )
            """
        )
        conn.execute(
            """
            create table if not exists stories (
                run_id integer not null,
                story_id text not null,
                title text not null,
                score real not null,
                sources_json text not null
            )
            """
        )


def save_run(path: Path, result: DigestResult, articles: list[Article], stories: list[Story]) -> None:
    init_storage(path)
    with sqlite3.connect(path) as conn:
        cursor = conn.execute(
            """
            insert into runs (generated_at, title, article_count, source_count, html_path, pdf_path, metadata_json)
            values (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                result.generated_at.isoformat(),
                result.title,
                result.article_count,
                result.source_count,
                result.html_path,
                result.pdf_path,
                json.dumps(result.metadata, default=str),
            ),
        )
        run_id = cursor.lastrowid
        conn.executemany(
            """
            insert into articles
            (run_id, article_id, source_name, title, url, canonical_url, limited_access, score, metadata_json)
            values (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    run_id,
                    article.id,
                    article.source_name,
                    article.title,
                    article.url,
                    article.canonical_url,
                    int(article.limited_access),
                    article.score,
                    json.dumps(article.metadata, default=str),
                )
                for article in articles
            ],
        )
        conn.executemany(
            """
            insert into stories (run_id, story_id, title, score, sources_json)
            values (?, ?, ?, ?, ?)
            """,
            [
                (
                    run_id,
                    story.id,
                    story.title,
                    story.score,
                    json.dumps([source.model_dump() for source in story.sources]),
                )
                for story in stories
            ],
        )

