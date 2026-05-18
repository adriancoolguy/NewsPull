from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from newsdigest.models import Story, StorySource
from newsdigest.rendering import render_digest_html, render_email_text, render_pdf


def test_rendering_writes_html_text_and_pdf(tmp_path: Path) -> None:
    story = Story(
        id="1",
        title="Test Story",
        summary="A concise summary.",
        why_it_matters="It matters for testing.",
        key_points=["Point one."],
        sources=[StorySource(name="Source", url="https://example.com", title="Source title")],
    )
    generated_at = datetime(2026, 5, 17, 6, 5, tzinfo=ZoneInfo("America/New_York"))
    html, path = render_digest_html(
        title="Digest",
        stories=[story],
        generated_at=generated_at,
        output_dir=tmp_path,
        metadata={"reading_minutes": 1},
    )
    text = render_email_text(title="Digest", stories=[story], generated_at=generated_at)
    pdf = render_pdf(html=html, stories=[story], output_dir=tmp_path)

    assert path.exists()
    assert "Test Story" in html
    assert "Test Story" in text
    assert pdf is None or pdf.exists()
    assert story.category in html
