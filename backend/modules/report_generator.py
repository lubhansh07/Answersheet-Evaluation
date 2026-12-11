"""
report_generator.py
--------------------
Generates professional PDF evaluation scorecards and Excel/CSV gradebooks.
"""

import io
import csv
import datetime
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch


def generate_pdf_report_bytes(student_name: str, exam_title: str, results: list, summary: dict, university_name: str = '') -> io.BytesIO:
    """
    Generate a styled PDF report card for an evaluated student exam sheet.
    """
    from xml.sax.saxutils import escape as _xml_escape
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=letter,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()

    # Custom styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=24,
        textColor=colors.HexColor('#0f172a'),
        alignment=1
    )

    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#64748b'),
        alignment=1
    )

    h2_style = ParagraphStyle(
        'SectionH2',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=13,
        leading=17,
        textColor=colors.HexColor('#1e293b'),
        spaceBefore=10,
        spaceAfter=6
    )

    body_style = ParagraphStyle(
        'Body',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=13,
        textColor=colors.HexColor('#334155')
    )

    badge_style = ParagraphStyle(
        'GradeBadge',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=14,
        leading=18,
        textColor=colors.HexColor('#2563eb'),
        alignment=1
    )

    story = []

    # 1. Header Banner
    univ_banner = _xml_escape(university_name) if university_name else "UniEval — Multi-University Examination &amp; Assessment Portal"
    story.append(Paragraph(univ_banner, title_style))
    story.append(Spacer(1, 4))
    timestamp = datetime.datetime.now().strftime("%B %d, %Y - %I:%M %p")
    story.append(Paragraph(f"Official Answer Script Evaluation Report &bull; Generated on {timestamp}", subtitle_style))
    story.append(Spacer(1, 12))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#3b82f6'), spaceAfter=14))

    # 2. Metadata & Overall Score Card Table
    ov_grade = summary.get('overall_grade', 'N/A')
    ov_pct = summary.get('overall_percentage', 0.0)
    ov_got = summary.get('total_obtained', 0.0)
    ov_max = summary.get('total_max', 0.0)
    ov_cat = summary.get('overall_category', 'N/A')

    meta_data = [
        [
            Paragraph(f"<b>Student Name:</b> {student_name or 'Anonymous'}", body_style),
            Paragraph(f"<b>Overall Grade:</b> <font color='#2563eb'><b>{ov_grade} ({ov_cat})</b></font>", body_style)
        ],
        [
            Paragraph(f"<b>Exam / Subject:</b> {exam_title or 'General Examination'}", body_style),
            Paragraph(f"<b>Total Score:</b> <b>{ov_got} / {ov_max} ({ov_pct}%)</b>", body_style)
        ],
        [
            Paragraph(f"<b>Questions Evaluated:</b> {len(results)}", body_style),
            Paragraph(f"<b>Scoring Engine:</b> {summary.get('scoring_method', 'NLP Ensemble')}", body_style)
        ]
    ]

    meta_table = Table(meta_data, colWidths=[270, 260])
    meta_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f8fafc')),
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#e2e8f0')),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ('RIGHTPADDING', (0, 0), (-1, -1), 10),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 14))

    # 3. Overall Feedback
    ov_fb = summary.get('overall_feedback', '')
    if ov_fb:
        fb_table = Table([[Paragraph(f"<b>Examiner Feedback:</b> {ov_fb}", body_style)]], colWidths=[530])
        fb_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#eff6ff')),
            ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#bfdbfe')),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('LEFTPADDING', (0, 0), (-1, -1), 10),
            ('RIGHTPADDING', (0, 0), (-1, -1), 10),
        ]))
        story.append(fb_table)
        story.append(Spacer(1, 16))

    # 4. Question-by-Question Breakdown
    story.append(Paragraph("Question-by-Question Evaluation Details", h2_style))
    story.append(Spacer(1, 6))

    for idx, r in enumerate(results, 1):
        qid = r.get('question_id') or f'Q{idx}'
        q_text = _xml_escape(str(r.get('question', f'Question {idx}')))
        got_m = r.get('obtained_marks', 0.0)
        max_m = r.get('max_marks', 0.0)
        pct = r.get('percentage', 0.0)
        grade = _xml_escape(str(r.get('grade', '-')))
        attended = r.get('attended', not r.get('is_unattempted', False))
        status_label = 'Attended' if attended else 'Unattempted'

        brief = r.get('answer_brief') or {}
        full_ans = str(r.get('student_answer') or brief.get('student_summary') or 'No response written.')
        stud_brief = _xml_escape(full_ans[:1200] + ('...' if len(full_ans) > 1200 else ''))
        fb = _xml_escape(str(brief.get('marks_rationale') or r.get('feedback', '')))

        bd = r.get('breakdown', {})
        cos_s = bd.get('cosine_similarity', 0.0)
        kw_s = bd.get('keyword_coverage', 0.0)
        len_s = bd.get('length_adequacy', 0.0)

        kw = r.get('keywords', {})
        matched_str = _xml_escape(', '.join(kw.get('matched', [])[:10]) or 'None')
        missing_str = _xml_escape(', '.join(kw.get('missing', [])[:8]) or 'None')

        q_rows = [
            [
                Paragraph(f"<b>{_xml_escape(str(qid))}: {q_text}</b>", body_style),
                Paragraph(f"<b>Marks: {got_m} / {max_m} ({pct}%) &nbsp;|&nbsp; Grade {grade} &nbsp;|&nbsp; {status_label}</b>", body_style)
            ],
            [
                Paragraph(f"<b>Student Written Answer:</b> {stud_brief}", body_style),
                Paragraph(
                    f"<b>Score Breakdown:</b> Semantic: <b>{cos_s}%</b> &bull; "
                    f"Keywords: <b>{kw_s}%</b> &bull; Length: <b>{len_s}%</b>", body_style
                )
            ],
            [
                Paragraph(f"<b>Evaluation Rationale:</b> {fb}", body_style),
                Paragraph(
                    f"<b>Matched:</b> {matched_str}<br/>"
                    f"<b>Missing:</b> <font color='#dc2626'>{missing_str}</font>", body_style
                )
            ]
        ]

        q_table = Table(q_rows, colWidths=[290, 240])
        q_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f1f5f9')),
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#cbd5e1')),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('LEFTPADDING', (0, 0), (-1, -1), 8),
            ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ]))

        story.append(KeepTogether([q_table, Spacer(1, 10)]))

    # Build PDF document
    doc.build(story)
    buf.seek(0)
    return buf


def generate_csv_gradebook_text(student_rows: list) -> str:
    """
    Generate CSV data for class gradebook export.
    student_rows is a list of dicts with:
      student_name, exam_title, total_obtained, total_max, percentage, grade, category, num_questions, timestamp
    """
    output = io.StringIO()
    writer = csv.writer(output)

    # Header
    writer.writerow([
        'Student Name', 'Exam / Subject', 'Total Obtained Marks', 'Max Marks',
        'Percentage (%)', 'Grade', 'Performance Category', 'Questions Count', 'Evaluation Date'
    ])

    for row in student_rows:
        writer.writerow([
            row.get('student_name', 'Student'),
            row.get('exam_title', 'General Exam'),
            row.get('total_obtained', 0.0),
            row.get('total_max', 0.0),
            row.get('percentage', 0.0),
            row.get('grade', '-'),
            row.get('category', '-'),
            row.get('num_questions', 1),
            row.get('timestamp', datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
        ])

    return output.getvalue()
