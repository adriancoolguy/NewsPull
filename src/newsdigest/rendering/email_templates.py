from __future__ import annotations

from datetime import datetime

from newsdigest.models import Story
from newsdigest.rendering.html import template_environment


def render_email_html(*, title: str, stories: list[Story], generated_at: datetime) -> str:
    template = template_environment().get_template("email.html.j2")
    return template.render(title=title, stories=stories, generated_at=generated_at)


def render_email_text(*, title: str, stories: list[Story], generated_at: datetime) -> str:
    template = template_environment().get_template("email.txt.j2")
    return template.render(title=title, stories=stories, generated_at=generated_at)

