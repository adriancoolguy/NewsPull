from __future__ import annotations

from datetime import datetime
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from newsdigest.categorization import group_stories
from newsdigest.models import Story


def template_environment() -> Environment:
    template_dir = Path(__file__).parent / "templates"
    return Environment(
        loader=FileSystemLoader(template_dir),
        autoescape=select_autoescape(["html", "xml"]),
        trim_blocks=True,
        lstrip_blocks=True,
    )


def render_digest_html(
    *,
    title: str,
    stories: list[Story],
    generated_at: datetime,
    output_dir: Path,
    metadata: dict[str, object] | None = None,
) -> tuple[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    env = template_environment()
    template = env.get_template("digest.html.j2")
    html = template.render(
        title=title,
        stories=stories,
        story_groups=group_stories(stories),
        generated_at=generated_at,
        metadata=metadata or {},
    )
    path = output_dir / "digest.html"
    path.write_text(html, encoding="utf-8")
    return html, path
