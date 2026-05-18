from __future__ import annotations

import logging
from pathlib import Path

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from newsdigest.categorization import group_stories
from newsdigest.models import Story

logger = logging.getLogger(__name__)


def render_pdf(*, html: str, stories: list[Story], output_dir: Path) -> Path | None:
    output_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = output_dir / "digest.pdf"

    try:
        from weasyprint import HTML  # type: ignore

        HTML(string=html).write_pdf(str(pdf_path))
        return pdf_path
    except Exception as exc:  # noqa: BLE001 - reportlab fallback is intentional.
        logger.info("WeasyPrint PDF generation unavailable, using ReportLab fallback: %s", exc)

    try:
        _render_reportlab_pdf(stories, pdf_path)
        return pdf_path
    except Exception as exc:  # noqa: BLE001
        logger.warning("PDF generation failed: %s", exc)
        return None


def _render_reportlab_pdf(stories: list[Story], pdf_path: Path) -> None:
    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(str(pdf_path), pagesize=letter, title="Newsdigest")
    flowables = [Paragraph("Morning Intelligence Briefing", styles["Title"]), Spacer(1, 12)]
    for group in group_stories(stories):
        flowables.append(Paragraph(str(group["category"]), styles["Heading1"]))
        flowables.append(Spacer(1, 8))
        for story in group["stories"]:
            flowables.append(Paragraph(story.title, styles["Heading2"]))
            flowables.append(Paragraph(story.summary, styles["BodyText"]))
            flowables.append(Spacer(1, 6))
            flowables.append(Paragraph(f"Why it matters: {story.why_it_matters}", styles["Italic"]))
            if story.background:
                flowables.append(Paragraph(f"Context: {story.background}", styles["BodyText"]))
            if story.key_points:
                flowables.append(Paragraph("Key points:", styles["Heading3"]))
                for point in story.key_points:
                    flowables.append(Paragraph(f"- {point}", styles["BodyText"]))
            if story.watch_next:
                flowables.append(Paragraph(f"Watch next: {story.watch_next}", styles["BodyText"]))
            for source in story.sources:
                flowables.append(Paragraph(f"{source.name}: {source.url}", styles["Code"]))
            flowables.append(Spacer(1, 12))
    doc.build(flowables)
