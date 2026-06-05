"""PDF report generation from structured analysis results."""

import logging
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)


def generate_pdf_report(analysis: dict, output_path: Path, source_filename: str) -> None:
    """Generate a formatted PDF report from document analysis results.

    Args:
        analysis: Structured analysis dict with summary, category, key_entities,
                  and suggested_next_steps.
        output_path: Destination path for the PDF file.
        source_filename: Original document filename shown in the report header.

    Raises:
        ImportError: If reportlab is not installed.
        IOError: If the output file cannot be written.
    """
    try:
        from reportlab.lib import colors  # type: ignore
        from reportlab.lib.pagesizes import A4  # type: ignore
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle  # type: ignore
        from reportlab.lib.units import cm  # type: ignore
        from reportlab.platypus import (  # type: ignore
            SimpleDocTemplate,
            Paragraph,
            Spacer,
            Table,
            TableStyle,
            HRFlowable,
        )
    except ImportError:
        raise ImportError(
            "reportlab is required for PDF generation. Install it with: pip install reportlab"
        )

    logger.info("Generating PDF report: %s", output_path.name)

    # ── Document setup ────────────────────────────────────────────────────────
    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
        title="Document Analysis Report",
        author="Document AI Pipeline",
    )

    styles = getSampleStyleSheet()

    # Custom styles
    title_style = ParagraphStyle(
        "CustomTitle",
        parent=styles["Title"],
        fontSize=22,
        spaceAfter=6,
        textColor=colors.HexColor("#1a1a2e"),
        fontName="Helvetica-Bold",
    )
    subtitle_style = ParagraphStyle(
        "Subtitle",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#555555"),
        spaceAfter=2,
    )
    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=13,
        spaceBefore=16,
        spaceAfter=6,
        textColor=colors.HexColor("#16213e"),
        fontName="Helvetica-Bold",
        borderPad=2,
    )
    body_style = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontSize=10,
        leading=15,
        textColor=colors.HexColor("#222222"),
    )
    bullet_style = ParagraphStyle(
        "Bullet",
        parent=body_style,
        leftIndent=14,
        bulletIndent=4,
        spaceBefore=3,
    )
    badge_style = ParagraphStyle(
        "Badge",
        parent=styles["Normal"],
        fontSize=11,
        fontName="Helvetica-Bold",
        textColor=colors.HexColor("#0f3460"),
    )
    footer_style = ParagraphStyle(
        "Footer",
        parent=styles["Normal"],
        fontSize=8,
        textColor=colors.HexColor("#888888"),
    )

    # ── Content elements ──────────────────────────────────────────────────────
    story: list = []

    # Header
    story.append(Paragraph("Document Analysis Report", title_style))
    story.append(Paragraph(f"Source: {source_filename}", subtitle_style))
    story.append(
        Paragraph(
            f"Generated: {datetime.now().strftime('%B %d, %Y at %H:%M')}",
            subtitle_style,
        )
    )
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#0f3460")))
    story.append(Spacer(1, 0.3 * cm))

    # Category badge
    category = analysis.get("category", "Unknown")
    story.append(Paragraph("Category", heading_style))
    story.append(Paragraph(f"▶  {category}", badge_style))

    # Summary
    story.append(Paragraph("Summary", heading_style))
    story.append(Paragraph(analysis.get("summary", "No summary available."), body_style))

    # Key Entities table
    entities: list[dict] = analysis.get("key_entities", [])
    story.append(Paragraph("Key Entities", heading_style))

    if entities:
        table_data = [
            [
                Paragraph("<b>Entity</b>", body_style),
                Paragraph("<b>Type</b>", body_style),
                Paragraph("<b>Relevance</b>", body_style),
            ]
        ]
        for entity in entities:
            table_data.append(
                [
                    Paragraph(entity.get("name", ""), body_style),
                    Paragraph(entity.get("type", ""), body_style),
                    Paragraph(entity.get("relevance", ""), body_style),
                ]
            )

        col_widths = [4 * cm, 3 * cm, 9.5 * cm]
        table = Table(table_data, colWidths=col_widths, repeatRows=1)
        table.setStyle(
            TableStyle(
                [
                    # Header row
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f3460")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, 0), 10),
                    # Body rows
                    ("FONTSIZE", (0, 1), (-1, -1), 9),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#f7f9fc"), colors.white]),
                    # Grid
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    # Rounded-ish look via box rule
                    ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#0f3460")),
                ]
            )
        )
        story.append(table)
    else:
        story.append(Paragraph("No key entities identified.", body_style))

    # Suggested Next Steps
    next_steps: list[str] = analysis.get("suggested_next_steps", [])
    story.append(Paragraph("Suggested Next Steps", heading_style))

    if next_steps:
        for i, step in enumerate(next_steps, start=1):
            story.append(Paragraph(f"{i}.&nbsp;&nbsp;{step}", bullet_style))
    else:
        story.append(Paragraph("No next steps provided.", body_style))

    story.append(Spacer(1, 1 * cm))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#cccccc")))
    story.append(Spacer(1, 0.2 * cm))
    story.append(
        Paragraph(
            "Generated by Document AI Pipeline • Powered by OpenAI GPT-4o-mini",
            footer_style,
        )
    )

    # Build
    doc.build(story)
    logger.info("PDF report saved to: %s", output_path)
