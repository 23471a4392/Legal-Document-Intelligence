import csv
import io
import json
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.db.models import Analysis, Document


CHARCOAL = colors.HexColor("#1C1917")
GOLD = colors.HexColor("#A6823B")
BURGUNDY = colors.HexColor("#7D2935")
IVORY_BG = colors.HexColor("#F7F3EB")
BORDER = colors.HexColor("#D6CFC2")
MUTED = colors.HexColor("#57534E")


def generate_pdf_report(document: Document, analysis: Analysis) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
        title=f"LegalLens Report - {document.original_filename}",
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "LLTitle", parent=styles["Heading1"], fontSize=18, textColor=CHARCOAL, spaceAfter=4
    )
    sub_style = ParagraphStyle(
        "LLSub", parent=styles["Normal"], fontSize=9, textColor=GOLD, spaceAfter=12
    )
    h2_style = ParagraphStyle(
        "LLH2", parent=styles["Heading2"], fontSize=13, textColor=BURGUNDY, spaceBefore=12, spaceAfter=6
    )
    body_style = ParagraphStyle(
        "LLBody", parent=styles["BodyText"], fontSize=9.5, leading=13, textColor=CHARCOAL, spaceAfter=6
    )
    small_style = ParagraphStyle(
        "LLSmall", parent=styles["BodyText"], fontSize=8.5, leading=11, textColor=MUTED, spaceAfter=4
    )

    story = []
    story.append(Paragraph("LEGALLENS – AI LEGAL DOCUMENT INTELLIGENCE REPORT", title_style))
    story.append(Paragraph("Understand Every Clause. Identify Every Risk.", sub_style))

    # Disclaimer Banner
    disclaimer = (
        "<b>LEGAL DISCLAIMER:</b> LegalLens provides AI-assisted document understanding and risk indicators. "
        "AI-generated risk scores and findings are NOT certified legal assessments and do not constitute legal advice "
        "or a substitute for review by a qualified lawyer."
    )
    story.append(Paragraph(disclaimer, small_style))
    story.append(Spacer(1, 8))

    # Document Info Table
    meta_rows = [
        ["Document Name", escape(document.original_filename)],
        ["Category", escape(analysis.document_category)],
        ["Pages / Size", f"{document.page_count} pages | {round(document.file_size / 1024, 1)} KB"],
        ["Analysis Date", analysis.created_at.strftime("%Y-%m-%d %H:%M UTC")],
        ["AI Provider / Model", f"{escape(analysis.provider_used)} ({escape(analysis.model_used)})"],
        ["Overall Risk Score", f"{analysis.overall_risk_score} / 100 ({escape(analysis.risk_level)})"],
        ["Review Priority", escape(analysis.review_priority)],
    ]
    meta_table = Table(meta_rows, colWidths=[1.8 * inch, 5.2 * inch])
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), IVORY_BG),
                ("TEXTCOLOR", (0, 0), (-1, -1), CHARCOAL),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(meta_table)
    story.append(Spacer(1, 10))

    # Executive Summary
    story.append(Paragraph("Executive Summary", h2_style))
    story.append(Paragraph(escape(analysis.executive_summary).replace("\n", "<br/>"), body_style))

    # Parties & Dates
    parties = json.loads(analysis.parties_json or "[]")
    if parties:
        story.append(Paragraph("Identified Parties", h2_style))
        for p in parties:
            story.append(
                Paragraph(
                    f"• <b>{escape(str(p.get('name', '')))}</b> — {escape(str(p.get('role', '')))} (Page {p.get('page_number', '?')})",
                    body_style,
                )
            )

    dates = json.loads(analysis.dates_deadlines_json or "[]")
    if dates:
        story.append(Paragraph("Key Dates & Deadlines", h2_style))
        for d in dates:
            story.append(
                Paragraph(
                    f"• <b>{escape(str(d.get('label', '')))}:</b> {escape(str(d.get('value', '')))} (Page {d.get('page_number', '?')})",
                    body_style,
                )
            )

    # Important Clauses & Risk Analysis
    clauses = json.loads(analysis.clauses_json or "[]")
    story.append(Paragraph(f"Extracted Clauses & Risk Analysis ({len(clauses)} findings)", h2_style))
    for idx, c in enumerate(clauses, 1):
        title = escape(str(c.get("clause_title", "Clause")))
        lvl = escape(str(c.get("risk_level", "Informational")))
        cat = escape(str(c.get("category", "")))
        pg = c.get("page_number", "?")
        story.append(Paragraph(f"<b>{idx}. {title}</b> [{lvl} | {cat} | Page {pg}]", body_style))
        if c.get("original_text"):
            story.append(Paragraph(f"<i>Excerpt: \"{escape(str(c.get('original_text'))[:600])}\"</i>", small_style))
        story.append(Paragraph(f"<b>Plain English:</b> {escape(str(c.get('explanation', '')))}", body_style))
        if c.get("why_it_matters"):
            story.append(Paragraph(f"<b>Why It Matters:</b> {escape(str(c.get('why_it_matters')))}", small_style))
        questions = c.get("lawyer_questions") or []
        if questions:
            q_text = "; ".join(escape(str(q)) for q in questions)
            story.append(Paragraph(f"<b>Questions for Counsel:</b> {q_text}", small_style))
        story.append(Spacer(1, 6))

    # Missing Clauses
    missing = json.loads(analysis.missing_clauses_json or "[]")
    if missing:
        story.append(Paragraph("Missing Clauses Detected", h2_style))
        for m in missing:
            story.append(
                Paragraph(
                    f"• <b>{escape(str(m.get('clause_name', '')))}</b> ({escape(str(m.get('importance', 'Medium')))}): "
                    f"{escape(str(m.get('explanation', '')))} — <i>Recommended: {escape(str(m.get('recommended_addition', '')))}</i>",
                    body_style,
                )
            )

    # Recommendations
    recs = json.loads(analysis.recommendations_json or "[]")
    if recs:
        story.append(Paragraph("Recommendations", h2_style))
        for r in recs:
            story.append(Paragraph(f"• {escape(str(r))}", body_style))

    doc.build(story)
    return buffer.getvalue()


def generate_csv_report(document: Document, analysis: Analysis) -> bytes:
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Document Name",
        "Analysis Date",
        "Overall Risk Score",
        "Document Risk Level",
        "Clause Title",
        "Category",
        "Risk Level",
        "Page Number",
        "Plain English Explanation",
        "Why It Matters",
        "Original Text Excerpt",
        "Suggested Lawyer Questions",
    ])

    clauses = json.loads(analysis.clauses_json or "[]")
    for c in clauses:
        writer.writerow([
            document.original_filename,
            analysis.created_at.strftime("%Y-%m-%d %H:%M UTC"),
            analysis.overall_risk_score,
            analysis.risk_level,
            c.get("clause_title", ""),
            c.get("category", ""),
            c.get("risk_level", ""),
            c.get("page_number", ""),
            c.get("explanation", ""),
            c.get("why_it_matters", ""),
            c.get("original_text", ""),
            " | ".join(c.get("lawyer_questions") or []),
        ])

    return output.getvalue().encode("utf-8-sig")
