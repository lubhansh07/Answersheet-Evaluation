"""
generate_docx_docs.py
Creates a formatted, comprehensive Word Document (.docx)
containing the complete project documentation for EvalAI.
"""

import os
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

def set_cell_background(cell, fill_hex):
    """Set background color of a table cell."""
    tcPr = cell._element.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    """Set inner margins (padding) for a table cell in dxa."""
    tcPr = cell._element.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m_name, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m_name}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def create_document():
    doc = Document()

    # Page Margins (1 inch all sides)
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)

    # Styles Setup
    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Calibri'
    normal_style.font.size = Pt(11)
    normal_style.font.color.rgb = RGBColor(0x1e, 0x29, 0x3b) # Slate 800

    # Colors
    NAVY = RGBColor(0x0f, 0x17, 0x2a)      # #0f172a
    INDIGO = RGBColor(0x31, 0x2e, 0x81)    # #312e81
    TEAL = RGBColor(0x0d, 0x94, 0x88)      # #0d9488
    GRAY_TEXT = RGBColor(0x47, 0x55, 0x69) # #475569

    # ─────────────────────────────────────────────────────────────
    # TITLE & SUBTITLE
    # ─────────────────────────────────────────────────────────────
    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_p.paragraph_format.space_before = Pt(0)
    title_p.paragraph_format.space_after = Pt(4)
    run_title = title_p.add_run("EvalAI: AI-Based Answer Sheet Evaluation System")
    run_title.font.name = 'Calibri'
    run_title.font.size = Pt(24)
    run_title.font.bold = True
    run_title.font.color.rgb = NAVY

    sub_p = doc.add_paragraph()
    sub_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub_p.paragraph_format.space_after = Pt(16)
    run_sub = sub_p.add_run("Comprehensive Technical Documentation, Architecture, Implementation & Workflow Guide")
    run_sub.font.name = 'Calibri'
    run_sub.font.size = Pt(13)
    run_sub.font.italic = True
    run_sub.font.color.rgb = TEAL

    # Meta Callout Box
    meta_table = doc.add_table(rows=1, cols=1)
    meta_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    meta_cell = meta_table.cell(0, 0)
    set_cell_background(meta_cell, "F1F5F9")
    set_cell_margins(meta_cell, top=140, bottom=140, left=200, right=200)
    meta_p = meta_cell.paragraphs[0]
    meta_p.paragraph_format.space_after = Pt(0)
    m1 = meta_p.add_run("Project Domain: ")
    m1.bold = True
    meta_p.add_run("Artificial Intelligence, Natural Language Processing, Computer Vision & Machine Learning\n")
    m2 = meta_p.add_run("Target Use Case: ")
    m2.bold = True
    meta_p.add_run("Automated Evaluation of Typed & Handwritten Subjective Examination Answer Sheets\n")
    m3 = meta_p.add_run("Core ML Performance: ")
    m3.bold = True
    meta_p.add_run("R² = 0.9493 (94.93%) | MAE = 0.0525 (avg error ~0.52 marks on 10-point scale) | 22-Feature Ensemble")

    doc.add_paragraph().paragraph_format.space_after = Pt(12)

    def add_heading_1(text):
        h = doc.add_paragraph()
        h.paragraph_format.space_before = Pt(18)
        h.paragraph_format.space_after = Pt(6)
        h.paragraph_format.keep_with_next = True
        run = h.add_run(text)
        run.font.name = 'Calibri'
        run.font.size = Pt(16)
        run.font.bold = True
        run.font.color.rgb = INDIGO
        return h

    def add_heading_2(text):
        h = doc.add_paragraph()
        h.paragraph_format.space_before = Pt(14)
        h.paragraph_format.space_after = Pt(4)
        h.paragraph_format.keep_with_next = True
        run = h.add_run(text)
        run.font.name = 'Calibri'
        run.font.size = Pt(13)
        run.font.bold = True
        run.font.color.rgb = TEAL
        return h

    def add_heading_3(text):
        h = doc.add_paragraph()
        h.paragraph_format.space_before = Pt(10)
        h.paragraph_format.space_after = Pt(2)
        h.paragraph_format.keep_with_next = True
        run = h.add_run(text)
        run.font.name = 'Calibri'
        run.font.size = Pt(11.5)
        run.font.bold = True
        run.font.color.rgb = NAVY
        return h

    def add_bullet(text, bold_prefix=""):
        p = doc.add_paragraph(style='List Bullet')
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(2)
        if bold_prefix:
            r_b = p.add_run(bold_prefix)
            r_b.bold = True
            r_b.font.color.rgb = NAVY
        p.add_run(text)
        return p

    def style_table(table, col_widths, headers, data):
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        # Header row
        hdr_row = table.rows[0]
        for idx, text in enumerate(headers):
            cell = hdr_row.cells[idx]
            cell.text = text
            set_cell_background(cell, "1E293B") # Dark slate
            set_cell_margins(cell, top=100, bottom=100, left=120, right=120)
            cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.LEFT
            for r in cell.paragraphs[0].runs:
                r.font.name = 'Calibri'
                r.font.size = Pt(10.5)
                r.font.bold = True
                r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        
        # Data rows
        for row_idx, row_data in enumerate(data):
            row = table.add_row()
            bg_color = "F8FAFC" if row_idx % 2 == 0 else "FFFFFF"
            for c_idx, val in enumerate(row_data):
                cell = row.cells[c_idx]
                cell.text = str(val)
                set_cell_background(cell, bg_color)
                set_cell_margins(cell, top=80, bottom=80, left=120, right=120)
                cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.LEFT
                for r in cell.paragraphs[0].runs:
                    r.font.name = 'Calibri'
                    r.font.size = Pt(10)
                    r.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

        # Set column widths
        for row in table.rows:
            for c_idx, w in enumerate(col_widths):
                row.cells[c_idx].width = Inches(w)

    # ─────────────────────────────────────────────────────────────
    # 1. EXECUTIVE SUMMARY
    # ─────────────────────────────────────────────────────────────
    add_heading_1("1. Executive Summary & Problem Statement")
    doc.add_paragraph(
        "Evaluation of subjective examination answer sheets in universities and academic institutions is a labor-intensive, "
        "time-consuming, and cognitively exhausting task. Human evaluators often suffer from grading fatigue, subjectivity, and "
        "unconscious bias. Furthermore, manual grading lacks instant, actionable feedback for students to identify conceptual deficiencies."
    )
    doc.add_paragraph(
        "EvalAI is an intelligent, automated answer sheet evaluation system designed to solve these challenges. "
        "It integrates Computer Vision (OpenCV), multi-engine Optical Character Recognition (OCR), Natural Language Processing (NLP), "
        "and Machine Learning (Stacking Ensemble Regressor) to provide rapid, precise, and objective evaluation of both typed and handwritten responses."
    )

    add_bullet(" Accepts plain text, high-resolution smartphone photographs (JPG/PNG), and multi-page scanned PDF booklets.", "Multi-Modal Document Processing:")
    add_bullet(" Corrects skew tilt, removes uneven shadow gradients, and sharpens handwriting strokes prior to OCR.", "Computer Vision Enhancement Pipeline:")
    add_bullet(" Recognizes valid student phrasing and technical synonyms through WordNet synset expansion and academic ontologies.", "Synonym-Aware Semantic Evaluation:")
    add_bullet(" Non-linear stacking ensemble model predicting score ratios based on 22 distinct lexical, syntactic, and semantic metrics.", "Trained Machine Learning Scorer:")
    add_bullet(" Live inspection pane enabling educators to verify handwriting scans alongside OCR text with real-time editing.", "Side-by-Side Verification Studio:")
    add_bullet(" Instant generation of printable A4 PDF scorecards and Excel-ready CSV class marksheets.", "Automated Reporting & Analytics:")

    # ─────────────────────────────────────────────────────────────
    # 2. TECHNOLOGY STACK
    # ─────────────────────────────────────────────────────────────
    add_heading_1("2. Technology Stack")
    
    tech_headers = ["Layer / Subsystem", "Technology", "Role & Key Capabilities"]
    tech_data = [
        ["Backend API Server", "Python 3.10+, Flask, Flask-CORS", "RESTful routing, multipart upload handling, CORS, session coordination"],
        ["Computer Vision", "OpenCV (cv2), Pillow (PIL), NumPy", "Deskewing (minAreaRect), shadow removal (morphological division), CLAHE"],
        ["OCR Engines", "Tesseract OCR (pytesseract), EasyOCR", "Primary industrial OCR engine with automatic PyTorch deep-learning fallback"],
        ["PDF Processing", "pypdfium2, pypdf, pdf2image", "Vector PDF rasterization into 300 DPI high-res images and booklet Q&A slicing"],
        ["NLP & Semantics", "NLTK (punkt, stopwords, WordNet)", "Tokenization, stopword filtering with negation preservation, synset matching"],
        ["Machine Learning", "scikit-learn, joblib, NumPy", "22-feature Stacking Ensemble Regressor, feature scaling (StandardScaler)"],
        ["Report Generation", "ReportLab, Python csv module", "Vector PDF scorecards, tabular CSV marksheets for Excel / Google Sheets"],
        ["Frontend UI / SPA", "HTML5, Vanilla CSS3, ES6 JS, Chart.js", "Dark glassmorphism UI, radial gauge meters, radar & bar analytics charts"],
    ]
    t1 = doc.add_table(rows=1, cols=3)
    style_table(t1, [1.5, 1.8, 3.2], tech_headers, tech_data)

    # ─────────────────────────────────────────────────────────────
    # 3. DETAILED SYSTEM ARCHITECTURE & WORKFLOW
    # ─────────────────────────────────────────────────────────────
    add_heading_1("3. Detailed System Architecture & Workflow")
    doc.add_paragraph(
        "The evaluation pipeline follows a multi-stage sequential architecture that transforms raw document inputs "
        "into structured scores, grades, and feedback:"
    )

    add_heading_2("Stage 1: Document Ingestion & Image Enhancement")
    doc.add_paragraph(
        "When an image or PDF is submitted, the system executes image normalization routines in modules/cv_enhancer.py:"
    )
    add_bullet("Detects text contour orientation using minAreaRect on inverted binarized strokes and applies affine warp rotation (within ±30°).", "Deskewing / Tilt Correction: ")
    add_bullet("Applies morphological background dilation (19x19 kernel) followed by median blur (21x21) and difference normalization to eliminate shadows from phone photos.", "Shadow Removal: ")
    add_bullet("Applies Contrast-Limited Adaptive Histogram Equalization (clipLimit=2.0, tileGridSize=(8,8)) to boost contrast of faint ink.", "CLAHE Contrast Optimization: ")
    add_bullet("Applies horizontal morphological erosion/dilation filtering to attenuate notebook ruled lines that interfere with OCR.", "Ruled-Line Attenuation: ")

    add_heading_2("Stage 2: Multi-Engine OCR & Booklet Question Parsing")
    doc.add_paragraph(
        "In modules/ocr.py, multi-page PDFs are rasterized into 300 DPI images via pypdfium2. "
        "The system executes Tesseract OCR with adaptive parameters. If Tesseract is unavailable or the text density is insufficient, "
        "it seamlessly switches to EasyOCR. The extracted text is parsed using regular expressions to detect question headers "
        "(e.g., 'Q1:', 'Question 2', 'Ans 3', '3(a)') and map student answers to the corresponding reference answers."
    )

    add_heading_2("Stage 3: NLP Text Preprocessing & Synset Expansion")
    doc.add_paragraph(
        "In modules/preprocessor.py, raw answers undergo structured linguistic normalization:"
    )
    add_bullet("Expands abbreviations (don't -> do not, won't -> will not).", "Contraction Expansion: ")
    add_bullet("Standard NLTK English stopwords are filtered out, but critical domain-altering words are preserved (e.g., 'not', 'no', 'nor', 'all', 'both', 'each', 'more', 'most').", "Domain-Preserving Stopword Filtering: ")
    add_bullet("WordNet Lemmatizer reduces words to dictionary lemmas, backed by morphological suffix rules.", "Safe Lemmatization: ")
    add_bullet("Queries WordNet synsets and an academic ontology dictionary to recognize synonyms (e.g., 'approach' for 'method', 'rapid' for 'fast').", "Synonym Extraction: ")

    add_heading_2("Stage 4: Feature Extraction & Machine Learning Scoring")
    doc.add_paragraph(
        "In modules/ml_scorer.py, a 22-dimensional numerical feature vector is constructed for each answer pair. "
        "The vector is scaled and fed into the trained Stacking Ensemble Regressor model to output an exact score ratio (0.0 to 1.0)."
    )

    # ─────────────────────────────────────────────────────────────
    # 4. 22-DIMENSIONAL ML FEATURE VECTOR
    # ─────────────────────────────────────────────────────────────
    add_heading_1("4. Machine Learning 22-Dimensional Feature Vector")
    doc.add_paragraph(
        "Rather than relying solely on surface word counts or simple string equality, the ML engine extracts 22 specialized "
        "numerical features capturing lexical, structural, statistical, and semantic alignment:"
    )

    feat_headers = ["#", "Feature Name", "Mathematical / Algorithmic Formulation", "Significance & Role"]
    feat_data = [
        ["1", "char_trigram", "Jaccard similarity on 3-character sub-word sliding windows: |A ∩ B| / |A ∪ B|", "Tolerates OCR character misrecognitions, typos, and spelling variations."],
        ["2", "length_adequacy", "Smooth non-linear logarithmic ratio of student to model answer length.", "Rewards thorough explanation depth without rewarding redundant fluff."],
        ["3", "keyword_coverage", "Fraction of reference answer key concepts present in student answer (with synonyms).", "Guarantees that mandatory technical terms and subject points are rewarded."],
        ["4", "levenshtein_ratio", "Normalized token-sorted Levenshtein edit distance similarity.", "Evaluates phrase-level alignment invariant to minor word reorderings."],
        ["5", "rouge_l_f1", "Harmonic mean of Longest Common Subsequence precision and recall.", "Measures sequential structural coherence and flow of explanation."],
        ["6", "char_4gram", "Jaccard similarity on 4-character sliding windows.", "High-confidence sub-word morphological root alignment."],
        ["7", "bm25_sim", "Best Matching 25 probabilistic relevance score with document length normalization.", "Evaluates term frequency and information retrieval significance."],
        ["8", "rouge_1_f1", "ROUGE-1 unigram overlap F1 harmonic mean.", "Captures basic vocabulary coverage independent of word order."],
        ["9", "bleu_score", "Modified n-gram precision (n=1,2) with smooth brevity penalty.", "Standard NLP evaluation metric for translation and text generation quality."],
        ["10", "lemma_overlap", "Jaccard similarity coefficient on lemmatized semantic token sets.", "Evaluates conceptual coverage independent of verb tenses and inflections."],
        ["11", "containment_ratio", "Fraction of reference answer terms contained in student submission.", "Direct measure of syllabus coverage."],
        ["12", "lcs_ratio", "Dynamic programming Longest Common Subsequence word ratio.", "Captures sentence structure and logical explanation order."],
        ["13", "char_bigram", "2-character sub-word Jaccard similarity.", "Robust spelling error tolerance on short tokens."],
        ["14", "jaccard_word", "Word-level token set intersection over union.", "Measures direct vocabulary overlap between answers."],
        ["15", "jaro_winkler_sim", "Jaro-Winkler string similarity with prefix scaling boost.", "Detects character-level edits and OCR letter misreadings."],
        ["16", "bigram_overlap", "Jaccard overlap on consecutive 2-word phrase bigrams.", "Checks for compound technical terminology (e.g. 'gradient descent')."],
        ["17", "rouge_2_f1", "ROUGE-2 consecutive bigram overlap F1 harmonic mean.", "Measures exact phrase structure and formulation accuracy."],
        ["18", "content_density", "Ratio of unique content lemmas to total student words (Type-Token Ratio).", "Rewards rich, diverse technical vocabulary."],
        ["19", "tfidf_cosine", "Cosine angle between TF-IDF unigram + bigram vectors.", "Measures global term specificity and topic importance weighting."],
        ["20", "trigram_overlap", "Jaccard overlap on consecutive 3-word phrase trigrams.", "Verifies multi-word standard definitions and formulas."],
        ["21", "synonym_coverage", "Fraction of core concepts recognized through WordNet synset expansion.", "Rewards students using valid alternative phrasing and advanced vocabulary."],
        ["22", "negation_match", "Polarity and negation alignment indicator (1.0 = consistent, <1.0 = penalty).", "Detects factual contradictions and inverted negation logic."],
    ]
    t2 = doc.add_table(rows=1, cols=4)
    style_table(t2, [0.4, 1.8, 2.3, 2.5], feat_headers, feat_data)

    # ─────────────────────────────────────────────────────────────
    # 5. GRADING SCALE & PEDAGOGICAL FEEDBACK
    # ─────────────────────────────────────────────────────────────
    add_heading_1("5. Grading Rubric, Grade Table & Feedback Engine")
    doc.add_paragraph(
        "The system converts the final predicted score ratio into marks, letter grades, and actionable pedagogical feedback:"
    )

    grade_headers = ["Score Range", "Grade", "Classification", "Standard Feedback Descriptor"]
    grade_data = [
        ["90% – 100%", "A+", "Excellent", "Outstanding answer! Comprehensive, accurate, and conceptually thorough."],
        ["75% – 89%", "A", "Good", "Strong answer demonstrating solid conceptual understanding."],
        ["60% – 74%", "B", "Average", "Satisfactory answer. Covers basic points but lacks key depth."],
        ["40% – 59%", "C", "Below Average", "Needs improvement. Several key concepts or explanations are missing."],
        ["0% – 39%", "D", "Poor / Fail", "Insufficient answer. Major concepts are absent or incomplete."],
    ]
    t3 = doc.add_table(rows=1, cols=4)
    style_table(t3, [1.2, 0.7, 1.4, 3.2], grade_headers, grade_data)

    doc.add_paragraph().paragraph_format.space_after = Pt(6)
    add_heading_2("Pedagogical Action Feedback Generation:")
    add_bullet("Explicitly lists technical terms found in the reference answer that the student omitted, guiding targeted revision.", "Missing Concept Highlighting: ")
    add_bullet("Recognizes when students used valid synonyms (e.g., crediting 'utilize' for 'use' or 'rapid' for 'fast') and congratulates strong vocabulary.", "Synonym Recognition: ")
    add_bullet("Warns students when an answer is substantially briefer than expected (< 50% length adequacy) and recommends adding examples.", "Length & Depth Guidance: ")
    add_bullet("Unattempted questions receive immediate 0 marks with a clear 'Question was skipped or left blank' status.", "Unattempted Answer Handling: ")

    # ─────────────────────────────────────────────────────────────
    # 6. FRONTEND EVALUATION MODES
    # ─────────────────────────────────────────────────────────────
    add_heading_1("6. Frontend User Interface & 5 Evaluation Modes")
    doc.add_paragraph(
        "The frontend application (frontend/index.html) is built with a custom dark navy glassmorphism design system "
        "and offers 5 specialized evaluation modes for different academic scenarios:"
    )

    mode_headers = ["Evaluation Mode", "Input Types", "Workflow & Capabilities"]
    mode_data = [
        ["1. Text Evaluation", "Typed plain text", "Instant single-question grading with customizable rubric sliders for Semantic Meaning, Key Concepts, and Length."],
        ["2. Single Answer (OCR)", "Photo / PDF of single answer", "Upload student sheet and/or model answer sheet. Includes interactive Side-by-Side OCR studio with live editing."],
        ["3. Single Booklet Evaluation", "Multi-page student PDF vs Master model PDF", "Parses complete examination booklets, automatically aligns questions (Q1, Q2, Q3...), and evaluates the entire paper."],
        ["4. Class / Multi-Student Batch", "Multiple student PDF/image files vs 1 Master key", "Evaluates entire classrooms simultaneously. Computes class average, pass rate, highest/lowest marks, and grade distribution charts."],
        ["5. Manual Batch", "Multi-question form entries", "Structured batch entry form for evaluating question papers with custom maximum marks per question."],
    ]
    t4 = doc.add_table(rows=1, cols=3)
    style_table(t4, [1.6, 1.8, 3.1], mode_headers, mode_data)

    # ─────────────────────────────────────────────────────────────
    # 7. REST API ENDPOINTS
    # ─────────────────────────────────────────────────────────────
    add_heading_1("7. RESTful API Specification")
    doc.add_paragraph("The Flask server (backend/app.py) provides the following REST API endpoints:")

    api_headers = ["HTTP Method", "Route", "Payload Type", "Description"]
    api_data = [
        ["GET", "/api/health", "None", "Health check reporting OCR engine readiness, ML model status, and PDF support."],
        ["POST", "/api/evaluate", "JSON", "Evaluates a single typed answer with optional custom rubric weights."],
        ["POST", "/api/ocr-preview", "multipart/form-data", "Extracts OCR text and returns base64 thumbnail for Side-by-Side verification studio."],
        ["POST", "/api/evaluate-image", "multipart/form-data", "Full OCR extraction + evaluation of student and/or model handwritten sheets."],
        ["POST", "/api/batch-evaluate", "JSON", "Evaluates a batch of multiple questions in a single JSON payload."],
        ["POST", "/api/evaluate-booklet", "multipart/form-data", "Parses and evaluates complete multi-page exam booklets against a master answer key."],
        ["POST", "/api/evaluate-class-batch", "multipart/form-data", "Classroom evaluation of multiple student answer sheets against one model paper."],
        ["POST", "/api/export-pdf-report", "JSON", "Generates and streams a formatted A4 PDF Scorecard document."],
        ["POST", "/api/export-csv-gradebook", "JSON", "Exports tabular class marksheet as Excel-compatible CSV file."],
        ["POST", "/api/export-report", "JSON", "Exports clean plain-text evaluation summary."],
        ["GET", "/api/samples", "None", "Returns pre-loaded sample questions across multiple subjects for testing."],
    ]
    t5 = doc.add_table(rows=1, cols=4)
    style_table(t5, [1.0, 1.8, 1.4, 2.3], api_headers, api_data)

    # ─────────────────────────────────────────────────────────────
    # 8. VERIFICATION & TEST SUITE
    # ─────────────────────────────────────────────────────────────
    add_heading_1("8. Verification & Automated Test Suite")
    doc.add_paragraph(
        "The system includes a comprehensive automated test suite (backend/test_all_cases.py) covering 14 test cases:"
    )
    add_bullet("Exact match returns Grade A+ with >= 9.0 marks.", "1. Exact Match Test: ")
    add_bullet("Alternative phrasing with valid synonyms receives full credit.", "2. Synonym / Paraphrasing Test: ")
    add_bullet("Ensures marks monotonically decrease: Excellent > Good > Average > Poor > Off-topic > Blank.", "3. Score Monotonicity Test: ")
    add_bullet("Verifies penalty when contradictory negative modifiers are introduced.", "4. Negation Penalty Test: ")
    add_bullet("Completely empty student answers strictly receive 0 marks.", "5. Blank / Unattempted Test: ")
    add_bullet("Verifies robust scoring for 1-word answers vs full explanations.", "6. Edge Case Length Tests: ")
    add_bullet("Confirms teacher-adjusted weights alter the final score accordingly.", "7. Custom Rubric Test: ")
    add_bullet("Tests multi-page booklet segmentation and multi-student classroom evaluation.", "8. Booklet & Class Tests: ")
    add_bullet("Confirms valid binary PDF scorecard and CSV gradebook exports.", "9. Exporters Test: ")

    # Save Document
    output_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "EvalAI_Project_Documentation.docx")
    doc.save(output_path)
    print(f"Documentation successfully created at: {output_path}")

if __name__ == "__main__":
    create_document()
