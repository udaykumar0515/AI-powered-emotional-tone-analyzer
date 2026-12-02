"""
export_utils.py – CSV and PDF export builders for MoodMentor reports.
"""

import csv
import io
from datetime import datetime, timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle


def format_emotion_display(emotion: str) -> str:
    """Format canonical emotion label for UI and report display ('neutral' -> 'Calm')."""
    e = (emotion or "neutral").strip().lower()
    if e == "love":
        return "Joy"
    if e == "neutral":
        return "Calm"
    return e.capitalize()


def build_history_csv(items: list[dict]) -> bytes:
    """Serialize analysis history or batch results into UTF-8 CSV bytes."""
    buf = io.StringIO()
    fieldnames = [
        "id",
        "created_at",
        "source_type",
        "dominant_emotion",
        "sentiment_label",
        "compound_score",
        "original_text",
    ]
    writer = csv.DictWriter(buf, fieldnames=fieldnames)
    writer.writeheader()
    for idx, item in enumerate(items, start=1):
        writer.writerow(
            {
                "id": item.get("id", item.get("saved_history_id", idx)),
                "created_at": (item.get("created_at") or "")[:19].replace("T", " "),
                "source_type": item.get("source_type", "text"),
                "dominant_emotion": format_emotion_display(item.get("dominant_emotion", "neutral")),
                "sentiment_label": item.get("sentiment_label", "Neutral"),
                "compound_score": round(float(item.get("compound_score", 0.0)), 4),
                "original_text": item.get("original_text", ""),
            }
        )
    return buf.getvalue().encode("utf-8")


def build_summary_pdf(
    items: list[dict],
    user_name: str = "User",
    title: str = "MoodMentor Emotional Wellness Report",
    analytics: dict | None = None,
    habits: list[dict] | None = None,
) -> bytes:
    """Generate a clean, printable PDF report summarizing reflections and wellness habits."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=letter,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
    )
    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("MM_H1", parent=styles["Heading1"], fontSize=16, textColor=colors.HexColor("#4a2545"), spaceAfter=6)
    h2 = ParagraphStyle("MM_H2", parent=styles["Heading2"], fontSize=12, textColor=colors.HexColor("#2b2d42"), spaceBefore=10, spaceAfter=4)
    body = ParagraphStyle("MM_Body", parent=styles["Normal"], fontSize=9.5, leading=13, spaceAfter=4)
    cell_style = ParagraphStyle("MM_Cell", parent=styles["Normal"], fontSize=8.5, leading=11)

    story = [
        Paragraph(title, h1),
        Paragraph(
            f"Prepared for: <b>{user_name}</b> &nbsp;|&nbsp; "
            f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} &nbsp;|&nbsp; "
            f"Entries Included: {len(items)}",
            body,
        ),
        Spacer(1, 0.1 * inch),
    ]

    if analytics:
        story.append(Paragraph("Wellness & Recommendation Overview", h2))
        story.append(
            Paragraph(
                f"Accepted Habits: <b>{analytics.get('accepted_count', 0)}</b> &nbsp;|&nbsp; "
                f"Rejected: <b>{analytics.get('rejected_count', 0)}</b> &nbsp;|&nbsp; "
                f"Acceptance Rate: <b>{analytics.get('acceptance_rate', 0.0):.1f}%</b> "
                f"(Target: &gt;= {analytics.get('target_threshold', 80.0):.0f}%)",
                body,
            )
        )

    if habits:
        story.append(Paragraph("Active Mindful Habits", h2))
        for h in habits[:8]:
            story.append(
                Paragraph(
                    f"• <b>{h.get('title', '')}</b> ({h.get('category', 'Wellness')}): {h.get('action_step', '')}",
                    body,
                )
            )

    story.append(Paragraph("Reflection & Emotion Breakdown", h2))
    if not items:
        story.append(Paragraph("No reflection entries match the current selection.", body))
    else:
        table_data = [["ID", "Tone", "Polarity", "Score", "Reflection Excerpt"]]
        for idx, item in enumerate(items[:50], start=1):
            rec_id = str(item.get("id", item.get("saved_history_id", idx)))
            tone = format_emotion_display(item.get("dominant_emotion", "neutral"))
            pol = item.get("sentiment_label", "Neutral")
            comp = f"{float(item.get('compound_score', 0.0)):+.2f}"
            raw_txt = (item.get("original_text") or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            excerpt = raw_txt[:140] + ("..." if len(raw_txt) > 140 else "")
            table_data.append([rec_id, tone, pol, comp, Paragraph(excerpt, cell_style)])

        tbl = Table(table_data, colWidths=[0.45 * inch, 0.8 * inch, 0.8 * inch, 0.6 * inch, 4.35 * inch])
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4a2545")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#f6f3f9"), colors.white]),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#dcd6e4")),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(tbl)

    story.append(Spacer(1, 0.15 * inch))
    story.append(
        Paragraph(
            "<i>Disclaimer: MoodMentor is an AI-assisted self-reflection tool for general wellness, "
            "not a medical or clinical diagnosis.</i>",
            body,
        )
    )

    doc.build(story)
    return buf.getvalue()
