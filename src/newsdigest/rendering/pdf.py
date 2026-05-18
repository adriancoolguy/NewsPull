from __future__ import annotations

import logging
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer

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
    styles.add(
        ParagraphStyle(
            name="DigestTitle",
            parent=styles["Title"],
            fontName="Times-Bold",
            fontSize=28,
            leading=32,
            textColor=colors.HexColor("#171615"),
            spaceAfter=8,
        )
    )
    styles.add(
        ParagraphStyle(
            name="DigestKicker",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8,
            leading=10,
            textColor=colors.HexColor("#0f6b5f"),
            uppercase=True,
            spaceAfter=6,
        )
    )
    styles.add(
        ParagraphStyle(
            name="DigestSection",
            parent=styles["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=15,
            textColor=colors.HexColor("#171615"),
            spaceBefore=16,
            spaceAfter=5,
        )
    )
    styles.add(
        ParagraphStyle(
            name="DigestStory",
            parent=styles["Heading2"],
            fontName="Times-Bold",
            fontSize=17,
            leading=20,
            textColor=colors.HexColor("#171615"),
            spaceBefore=10,
            spaceAfter=6,
        )
    )
    styles.add(
        ParagraphStyle(
            name="DigestBody",
            parent=styles["BodyText"],
            fontName="Times-Roman",
            fontSize=10.5,
            leading=14.5,
            textColor=colors.HexColor("#171615"),
            spaceAfter=7,
        )
    )
    styles.add(
        ParagraphStyle(
            name="DigestNote",
            parent=styles["BodyText"],
            fontName="Helvetica",
            fontSize=9,
            leading=12,
            leftIndent=8,
            borderColor=colors.HexColor("#a8701a"),
            borderWidth=0,
            borderPadding=0,
            textColor=colors.HexColor("#30383f"),
            spaceAfter=7,
        )
    )
    styles.add(
        ParagraphStyle(
            name="DigestSource",
            parent=styles["Code"],
            fontName="Helvetica",
            fontSize=7.5,
            leading=9.5,
            textColor=colors.HexColor("#68635d"),
        )
    )
    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=letter,
        title="Newsdigest",
        leftMargin=0.72 * inch,
        rightMargin=0.72 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
    )
    flowables = [
        Paragraph("PERSONAL INTELLIGENCE BRIEFING", styles["DigestKicker"]),
        Paragraph("Morning Intelligence Briefing", styles["DigestTitle"]),
        HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#171615"), spaceAfter=14),
    ]
    for group in group_stories(stories):
        flowables.append(Paragraph(str(group["category"]).upper(), styles["DigestSection"]))
        flowables.append(HRFlowable(width="100%", thickness=0.7, color=colors.HexColor("#ddd6cc"), spaceAfter=6))
        flowables.append(Spacer(1, 8))
        for story in group["stories"]:
            flowables.append(Paragraph(story.title, styles["DigestStory"]))
            flowables.append(Paragraph(story.summary, styles["DigestBody"]))
            flowables.append(Spacer(1, 6))
            flowables.append(Paragraph(f"<b>Why it matters:</b> {story.why_it_matters}", styles["DigestNote"]))
            if story.background:
                flowables.append(Paragraph(f"<b>Context:</b> {story.background}", styles["DigestBody"]))
            if story.key_points:
                flowables.append(Paragraph("<b>Key points:</b>", styles["DigestBody"]))
                for point in story.key_points:
                    flowables.append(Paragraph(f"- {point}", styles["DigestBody"]))
            if story.watch_next:
                flowables.append(Paragraph(f"<b>Watch next:</b> {story.watch_next}", styles["DigestBody"]))
            for source in story.sources:
                flowables.append(Paragraph(f"{source.name}: {source.url}", styles["DigestSource"]))
            flowables.append(Spacer(1, 14))
    doc.build(flowables)
