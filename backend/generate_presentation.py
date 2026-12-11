"""
generate_presentation.py
------------------------
Generates an executive, highly-polished, 11-slide PowerPoint presentation (.pptx)
for EvalAI Major Project Phase-2 based on project documentation and synopsis.
"""

import os
import pptx
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

# ─────────────────────────────────────────────────────────────────────────────
# Color Palette & Styling Tokens
# ─────────────────────────────────────────────────────────────────────────────
DARK_BG     = RGBColor(0x0F, 0x17, 0x2A)  # Slate 900
CARD_BG     = RGBColor(0x1E, 0x29, 0x3B)  # Slate 800
CARD_BORDER = RGBColor(0x33, 0x41, 0x55)  # Slate 700
ACCENT_BLUE = RGBColor(0x38, 0xBD, 0xF8)  # Sky 400
ACCENT_IND  = RGBColor(0x81, 0x8C, 0xF8)  # Indigo 400
ACCENT_TEAL = RGBColor(0x2D, 0xD4, 0xBF)  # Teal 400
ACCENT_GOLD = RGBColor(0xFB, 0xBF, 0x24)  # Amber 400
TEXT_WHITE  = RGBColor(0xF8, 0xFA, 0xFC)  # Slate 50
TEXT_MUTED  = RGBColor(0x94, 0xA3, 0xB8)  # Slate 400
TEXT_DARK   = RGBColor(0x0F, 0x17, 0x2A)  # Slate 900
LIGHT_BG    = RGBColor(0xF8, 0xFA, 0xFC)  # Slate 50
LIGHT_CARD  = RGBColor(0xFF, 0xFF, 0xFF)  # White
LIGHT_BORDER= RGBColor(0xE2, 0xE8, 0xF0)  # Slate 200


def create_deck():
    prs = Presentation()
    # 16:9 Widescreen dimensions
    prs.slide_width  = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout     = prs.slide_layouts[6]

    def add_blank_slide(bg_color=DARK_BG):
        slide = prs.slides.add_slide(blank_layout)
        # Background rect
        bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
        bg.fill.solid()
        bg.fill.fore_color.rgb = bg_color
        bg.line.fill.background()
        return slide

    def add_header(slide, title_text, category_text="MAJOR PROJECT PHASE-2"):
        # Category pill
        cat_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.45), Inches(11.7), Inches(0.35))
        tf_c = cat_box.text_frame
        tf_c.word_wrap = True
        tf_c.margin_left = tf_c.margin_top = tf_c.margin_right = tf_c.margin_bottom = 0
        p_c = tf_c.paragraphs[0]
        p_c.text = category_text.upper()
        p_c.font.size = Pt(10)
        p_c.font.bold = True
        p_c.font.color.rgb = ACCENT_TEAL
        p_c.font.name = "Calibri"

        # Main Title
        title_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.75), Inches(11.7), Inches(0.65))
        tf_t = title_box.text_frame
        tf_t.word_wrap = True
        tf_t.margin_left = tf_t.margin_top = tf_t.margin_right = tf_t.margin_bottom = 0
        p_t = tf_t.paragraphs[0]
        p_t.text = title_text
        p_t.font.size = Pt(22)
        p_t.font.bold = True
        p_t.font.color.rgb = TEXT_WHITE
        p_t.font.name = "Calibri"

        # Accent line under header
        line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(1.42), Inches(11.733), Inches(0.02))
        line.fill.solid()
        line.fill.fore_color.rgb = CARD_BORDER
        line.line.fill.background()

    def add_card(slide, left, top, width, height, bg_color=CARD_BG, border_color=CARD_BORDER):
        card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
        card.fill.solid()
        card.fill.fore_color.rgb = bg_color
        card.line.color.rgb = border_color
        card.line.width = Pt(1)
        return card

    # ─────────────────────────────────────────────────────────────────────────
    # SLIDE 1: Title & Project Identification
    # ─────────────────────────────────────────────────────────────────────────
    s1 = add_blank_slide(DARK_BG)
    
    # Institution Badge
    inst_box = s1.shapes.add_textbox(Inches(1.0), Inches(0.8), Inches(11.3), Inches(0.6))
    tf1 = inst_box.text_frame
    p1 = tf1.paragraphs[0]
    p1.text = "VISVESVARAYA TECHNOLOGICAL UNIVERSITY | BELAGAVI"
    p1.font.size = Pt(11)
    p1.font.bold = True
    p1.font.color.rgb = ACCENT_TEAL
    p1.font.name = "Calibri"

    p1_sub = tf1.add_paragraph()
    p1_sub.text = "Nitte Meenakshi Institute of Technology, Bengaluru — Department of CSBS"
    p1_sub.font.size = Pt(10)
    p1_sub.font.color.rgb = TEXT_MUTED

    # Title Card
    t_card = add_card(s1, 1.0, 1.6, 11.33, 2.6, bg_color=RGBColor(0x13, 0x1E, 0x36), border_color=RGBColor(0x3B, 0x82, 0xF6))
    t_box = s1.shapes.add_textbox(Inches(1.3), Inches(1.85), Inches(10.7), Inches(2.1))
    tf_t = t_box.text_frame
    tf_t.word_wrap = True
    
    pt1 = tf_t.paragraphs[0]
    pt1.text = "EvalAI: AI-Based Automated Answer Sheet Evaluation System"
    pt1.font.size = Pt(26)
    pt1.font.bold = True
    pt1.font.color.rgb = TEXT_WHITE

    pt2 = tf_t.add_paragraph()
    pt2.text = "Using Multi-Modal Computer Vision, Multi-Engine OCR, NLP & Machine Learning Ensemble"
    pt2.font.size = Pt(14)
    pt2.font.color.rgb = ACCENT_BLUE

    pt3 = tf_t.add_paragraph()
    pt3.text = "Major Project Work — Phase 2 Presentation | Academic Year 2026–27"
    pt3.font.size = Pt(11)
    pt3.font.color.rgb = ACCENT_GOLD

    # Authors Card (Left)
    add_card(s1, 1.0, 4.45, 5.5, 2.3)
    a_box = s1.shapes.add_textbox(Inches(1.25), Inches(4.6), Inches(5.0), Inches(2.0))
    tfa = a_box.text_frame
    pa1 = tfa.paragraphs[0]
    pa1.text = "PROJECT TEAM (BATCH CSBS-2027)"
    pa1.font.size = Pt(11)
    pa1.font.bold = True
    pa1.font.color.rgb = ACCENT_TEAL

    authors = [
        ("Aryan Tiwari", "1NT23CB009"),
        ("Lubhansh Sharma", "1NT23CB026"),
        ("Muskan Kumari", "1NT23CB034")
    ]
    for name, usn in authors:
        p = tfa.add_paragraph()
        p.text = f"• {name} ({usn})"
        p.font.size = Pt(11)
        p.font.color.rgb = TEXT_WHITE

    # Guidance Card (Right)
    add_card(s1, 6.83, 4.45, 5.5, 2.3)
    g_box = s1.shapes.add_textbox(Inches(7.1), Inches(4.6), Inches(5.0), Inches(2.0))
    tfg = g_box.text_frame
    pg1 = tfg.paragraphs[0]
    pg1.text = "PROJECT GUIDANCE"
    pg1.font.size = Pt(11)
    pg1.font.bold = True
    pg1.font.color.rgb = ACCENT_TEAL

    pg2 = tfg.add_paragraph()
    pg2.text = "Dr. Archana Naik"
    pg2.font.size = Pt(14)
    pg2.font.bold = True
    pg2.font.color.rgb = TEXT_WHITE

    pg3 = tfg.add_paragraph()
    pg3.text = "Head of the Department\nDepartment of Computer Science and Business Systems\nNitte Meenakshi Institute of Technology, Bengaluru"
    pg3.font.size = Pt(10.5)
    pg3.font.color.rgb = TEXT_MUTED

    # ─────────────────────────────────────────────────────────────────────────
    # SLIDE 2: Problem Statement & Motivation
    # ─────────────────────────────────────────────────────────────────────────
    s2 = add_blank_slide(DARK_BG)
    add_header(s2, "Problem Statement & Educational Motivation")

    # 3 Column Cards
    col_w = 3.64
    gap = 0.4
    start_x = 0.8

    cards_data = [
        ("The Manual Grading Bottleneck", ACCENT_BLUE, [
            ("Cognitive Fatigue & Inconsistency", "Human evaluators grade thousands of subjective papers, leading to subjective grading fatigue and variance over time."),
            ("Time-Consuming & Slow", "Manual evaluation requires 15–20 minutes per exam booklet, creating prolonged score declaration delays."),
            ("High Evaluation Costs", "Academic institutions spend enormous logistical resources and examiner compensation budgets.")
        ]),
        ("Lack of Student Growth Feedback", ACCENT_GOLD, [
            ("Numerical Marks Without Rationale", "Students receive only final marks without granular feedback explaining why marks were deducted."),
            ("No Missing Concept Highlighting", "Traditional marks don't indicate what technical terms or definitions were omitted."),
            ("Delayed Remediation", "Feedback arrives too late to help students prepare for upcoming assessments.")
        ]),
        ("Phase-1 Limitations vs Phase-2 Goal", ACCENT_TEAL, [
            ("Phase-1 Proof-of-Concept", "Demonstrated basic NLP text similarity on typed text; lacked handwritten OCR, booklet parsing, and deep ML accuracy."),
            ("Phase-2 System Objectives", "Build an autonomous, multi-modal pipeline supporting typed text, phone photos, multi-page PDFs, and 22-dimensional ML scoring.")
        ])
    ]

    for idx, (title, color, points) in enumerate(cards_data):
        x = start_x + idx * (col_w + gap)
        add_card(s2, x, 1.7, col_w, 5.2)
        
        box = s2.shapes.add_textbox(Inches(x + 0.2), Inches(1.9), Inches(col_w - 0.4), Inches(4.8))
        tf = box.text_frame
        tf.word_wrap = True
        
        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(13)
        p.font.bold = True
        p.font.color.rgb = color

        for p_title, p_desc in points:
            pt = tf.add_paragraph()
            pt.text = f"\n▸ {p_title}"
            pt.font.size = Pt(11)
            pt.font.bold = True
            pt.font.color.rgb = TEXT_WHITE
            
            pd = tf.add_paragraph()
            pd.text = p_desc
            pd.font.size = Pt(9.5)
            pd.font.color.rgb = TEXT_MUTED

    # ─────────────────────────────────────────────────────────────────────────
    # SLIDE 3: Project Objectives & Phase-2 Deliverables
    # ─────────────────────────────────────────────────────────────────────────
    s3 = add_blank_slide(DARK_BG)
    add_header(s3, "Phase-2 Objectives & Core System Capabilities")

    objs = [
        ("Multi-Modal Document Processing", "Support plain text, smartphone images (JPG/PNG), scanned PDF booklets, Word (.docx), Excel, and OMR sheets."),
        ("Computer Vision Enhancement", "Automate image deskewing (±30°), shadow removal, CLAHE contrast boost, and notebook ruled-line attenuation."),
        ("Multi-Engine Hybrid OCR", "Dual Tesseract + PyTorch EasyOCR deep-learning fallback with automatic 300 DPI PDF rasterization."),
        ("Synonym-Aware NLP Semantics", "Integrate WordNet synset expansion and academic ontologies to reward valid student vocabulary and paraphrasing."),
        ("22-Dimensional ML Stacking Scorer", "Implement Stacking Ensemble Regressor capturing lexical, syntactic, structural, ROUGE, BLEU, and BM25 signals."),
        ("Side-by-Side Verification Studio", "Provide interactive teacher-in-the-loop inspection pane to review scan thumbnails and edit OCR text live before grading."),
        ("5 Specialized Evaluation Modes", "Support Typed Text, Single OCR Answer, Full Booklet Ingestion, Classroom Batch Grading, and Manual Batch Entry."),
        ("Automated Reporting & Analytics", "Instant one-click generation of printable A4 PDF Scorecards (ReportLab) and Excel-compatible CSV Gradebooks.")
    ]

    for idx, (head, body) in enumerate(objs):
        row = idx // 2
        col = idx % 2
        x = 0.8 + col * 5.95
        y = 1.7 + row * 1.28
        
        add_card(s3, x, y, 5.78, 1.15)
        box = s3.shapes.add_textbox(Inches(x + 0.2), Inches(y + 0.12), Inches(5.38), Inches(0.95))
        tf = box.text_frame
        tf.word_wrap = True
        
        p = tf.paragraphs[0]
        p.text = f"{idx+1}. {head}"
        p.font.size = Pt(11.5)
        p.font.bold = True
        p.font.color.rgb = ACCENT_BLUE if col == 0 else ACCENT_TEAL

        p2 = tf.add_paragraph()
        p2.text = body
        p2.font.size = Pt(9.5)
        p2.font.color.rgb = TEXT_MUTED

    # ─────────────────────────────────────────────────────────────────────────
    # SLIDE 4: System Architecture & Workflow Pipeline
    # ─────────────────────────────────────────────────────────────────────────
    s4 = add_blank_slide(DARK_BG)
    add_header(s4, "End-to-End System Architecture & Pipeline")

    # Workflow Steps
    steps = [
        ("1. Ingestion", "Plain Text / Photos / Multi-Page PDFs"),
        ("2. CV Preprocessing", "Deskew, Shadow Removal, CLAHE"),
        ("3. OCR & Parsing", "Tesseract + EasyOCR + Q&A Regex"),
        ("4. NLP Semantics", "Contractions, WordNet Synset Expansion"),
        ("5. Feature Vector", "22-Dim Continuous NLP Signals"),
        ("6. ML Ensemble", "Stacking Ensemble Score Prediction"),
        ("7. Feedback Engine", "Rubric Scoring & Pedagogical Advice"),
        ("8. Reporting", "PDF Scorecards & CSV Gradebooks")
    ]

    step_w = 1.34
    step_gap = 0.14
    for idx, (s_name, s_desc) in enumerate(steps):
        sx = 0.8 + idx * (step_w + step_gap)
        add_card(s4, sx, 1.7, step_w, 1.8, bg_color=RGBColor(0x1E, 0x29, 0x3B), border_color=ACCENT_BLUE if idx % 2 == 0 else ACCENT_TEAL)
        
        box = s4.shapes.add_textbox(Inches(sx + 0.08), Inches(1.8), Inches(step_w - 0.16), Inches(1.6))
        tf = box.text_frame
        tf.word_wrap = True
        
        p = tf.paragraphs[0]
        p.text = s_name
        p.font.size = Pt(10)
        p.font.bold = True
        p.font.color.rgb = ACCENT_GOLD if idx == 5 else TEXT_WHITE
        p.alignment = PP_ALIGN.CENTER

        p2 = tf.add_paragraph()
        p2.text = s_desc
        p2.font.size = Pt(8.5)
        p2.font.color.rgb = TEXT_MUTED
        p2.alignment = PP_ALIGN.CENTER

    # Lower Architectural Subsystems (3 Cards)
    sub_w = 3.64
    sub_data = [
        ("Frontend Client Layer", ACCENT_BLUE, [
            "Dark Glassmorphism Single Page App (SPA)",
            "Chart.js Radar, Radial Gauges & Bar Distributions",
            "Real-time Rubric Sliders (Semantic, Key Concepts, Length)",
            "Side-by-Side Dual Image/Text Verification Pane"
        ]),
        ("Backend RESTful Engine (Flask)", ACCENT_TEAL, [
            "REST API with CORS & multipart/form-data upload handling",
            "Thread-pool asynchronous parallel student batch processor",
            "ReportLab vector A4 PDF Scorecard stream generator",
            "CSV Gradebook marksheet serializer for Excel/Sheets"
        ]),
        ("Core AI / ML Scorer Subsystem", ACCENT_GOLD, [
            "22-Dimensional continuous lexical & semantic feature vector",
            "Stacking Ensemble: HistGB + ExtraTrees + RF + Ridge",
            "NLTK WordNet synsets & domain-preserving negation filter",
            "Automatic zero-mark handling for unattempted answers"
        ])
    ]

    for idx, (title, color, items) in enumerate(sub_data):
        x = 0.8 + idx * (sub_w + 0.4)
        add_card(s4, x, 3.75, sub_w, 3.15)
        
        box = s4.shapes.add_textbox(Inches(x + 0.2), Inches(3.9), Inches(sub_w - 0.4), Inches(2.9))
        tf = box.text_frame
        tf.word_wrap = True
        
        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(12)
        p.font.bold = True
        p.font.color.rgb = color

        for it in items:
            p_it = tf.add_paragraph()
            p_it.text = f"• {it}"
            p_it.font.size = Pt(9.5)
            p_it.font.color.rgb = TEXT_WHITE

    # ─────────────────────────────────────────────────────────────────────────
    # SLIDE 5: Computer Vision & Multi-Engine OCR Pipeline
    # ─────────────────────────────────────────────────────────────────────────
    s5 = add_blank_slide(DARK_BG)
    add_header(s5, "Computer Vision Enhancement & Multi-Engine OCR")

    # Left: CV Enhancer
    add_card(s5, 0.8, 1.7, 5.65, 5.2)
    box_cv = s5.shapes.add_textbox(Inches(1.05), Inches(1.9), Inches(5.15), Inches(4.8))
    tf_cv = box_cv.text_frame
    tf_cv.word_wrap = True
    
    pcv1 = tf_cv.paragraphs[0]
    pcv1.text = "OpenCV Image Preprocessing Pipeline"
    pcv1.font.size = Pt(13)
    pcv1.font.bold = True
    pcv1.font.color.rgb = ACCENT_BLUE

    cv_points = [
        ("Auto-Deskewing & Tilt Correction", "Uses minAreaRect bounding orientation on inverted text strokes; applies cubic affine warp rotation within ±30° to straighten phone camera angles."),
        ("Morphological Shadow Removal", "Dilates background lighting (19x19 kernel), applies 21x21 median blur, and calculates difference normalization to eliminate uneven shadows."),
        ("CLAHE Contrast Boost", "Contrast-Limited Adaptive Histogram Equalization (clipLimit=2.0, tileGridSize=(8,8)) sharpens faint pencil & ballpoint ink strokes."),
        ("Ruled-Line Attenuation", "Horizontal morphological erosion/dilation filtering attenuates printed lined notebook guides that disrupt character recognition.")
    ]
    for h, d in cv_points:
        p = tf_cv.add_paragraph()
        p.text = f"\n▸ {h}"
        p.font.size = Pt(10.5)
        p.font.bold = True
        p.font.color.rgb = TEXT_WHITE
        p_d = tf_cv.add_paragraph()
        p_d.text = d
        p_d.font.size = Pt(9)
        p_d.font.color.rgb = TEXT_MUTED

    # Right: Multi-Engine OCR & Booklet Parsing
    add_card(s5, 6.88, 1.7, 5.65, 5.2)
    box_ocr = s5.shapes.add_textbox(Inches(7.13), Inches(1.9), Inches(5.15), Inches(4.8))
    tf_ocr = box_ocr.text_frame
    tf_ocr.word_wrap = True
    
    pocr1 = tf_ocr.paragraphs[0]
    pocr1.text = "Multi-Engine OCR & Booklet Ingestion"
    pocr1.font.size = Pt(13)
    pocr1.font.bold = True
    pocr1.font.color.rgb = ACCENT_TEAL

    ocr_points = [
        ("Primary Engine — Tesseract OCR", "Lightweight industrial OCR with adaptive page segmentation (PSM 6/3) for clean typed and legible handwriting."),
        ("Deep-Learning Fallback — EasyOCR", "PyTorch deep-learning CRAFT text detection + ResNet-LSTM recognition fallback for noisy or curved handwritten text."),
        ("300 DPI Vector PDF Rasterization", "Uses pypdfium2 for lossless high-resolution rendering of multi-page student exam booklets."),
        ("Question-Answer Booklet Parsing", "Regex parsing detects Q1, Question 2, Ans 3, 3(a), aligning student answers to master answer keys automatically.")
    ]
    for h, d in ocr_points:
        p = tf_ocr.add_paragraph()
        p.text = f"\n▸ {h}"
        p.font.size = Pt(10.5)
        p.font.bold = True
        p.font.color.rgb = TEXT_WHITE
        p_d = tf_ocr.add_paragraph()
        p_d.text = d
        p_d.font.size = Pt(9)
        p_d.font.color.rgb = TEXT_MUTED

    # ─────────────────────────────────────────────────────────────────────────
    # SLIDE 6: NLP Semantic Preprocessing & Synonym Expansion
    # ─────────────────────────────────────────────────────────────────────────
    s6 = add_blank_slide(DARK_BG)
    add_header(s6, "NLP Linguistic Preprocessing & Semantic Synsets")

    nlp_cards = [
        ("Contraction & Linguistic Normalization", ACCENT_BLUE, [
            ("Contraction Expansion", "Expands informal shortforms (don't -> do not, won't -> will not, it's -> it is)."),
            ("Case & Punctuation Folding", "Converts raw text to canonical lowercase tokens while preserving mathematical notation and hyphens.")
        ]),
        ("Domain-Preserving Stopword Filtering", ACCENT_TEAL, [
            ("Negation Preservation", "Preserves critical truth-value modifiers ('not', 'no', 'nor', 'never', 'none', 'neither') to detect factual inversions."),
            ("Noise Elimination", "Removes high-frequency grammatical fillers ('is', 'the', 'a', 'and') to isolate core technical vocabulary.")
        ]),
        ("WordNet Lemmatization & Suffix Analysis", ACCENT_IND, [
            ("Base Form Reduction", "Reduces inflected verb forms and plural nouns to standardized dictionary lemmas (e.g. 'processes' -> 'process')."),
            ("Grammar Invariance", "Evaluates fundamental conceptual meaning regardless of student's grammatical tense or sentence voice.")
        ]),
        ("Synonym Expansion & Academic Ontologies", ACCENT_GOLD, [
            ("Synset Expansion", "Queries WordNet synsets (e.g. crediting 'utilize' for 'use', 'rapid' for 'fast', 'methodology' for 'approach')."),
            ("Vocabulary Reward", "Congratulates students using rich academic synonyms without penalizing deviation from master key phrasing.")
        ])
    ]

    for idx, (title, col_c, points) in enumerate(nlp_cards):
        r = idx // 2
        c = idx % 2
        cx = 0.8 + c * 5.95
        cy = 1.7 + r * 2.65
        
        add_card(s6, cx, cy, 5.78, 2.45)
        box = s6.shapes.add_textbox(Inches(cx + 0.2), Inches(cy + 0.15), Inches(5.38), Inches(2.15))
        tf = box.text_frame
        tf.word_wrap = True
        
        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(12)
        p.font.bold = True
        p.font.color.rgb = col_c

        for pt_h, pt_d in points:
            p1 = tf.add_paragraph()
            p1.text = f"• {pt_h}: {pt_d}"
            p1.font.size = Pt(9.5)
            p1.font.color.rgb = TEXT_WHITE

    # ─────────────────────────────────────────────────────────────────────────
    # SLIDE 7: 22-Dimensional ML Feature Vector & Stacking Model
    # ─────────────────────────────────────────────────────────────────────────
    s7 = add_blank_slide(DARK_BG)
    add_header(s7, "22-Dimensional Feature Space & Stacking Ensemble")

    # Left: Feature Table Card
    add_card(s7, 0.8, 1.7, 7.3, 5.2)
    box_ft = s7.shapes.add_textbox(Inches(1.0), Inches(1.85), Inches(6.9), Inches(4.9))
    tf_ft = box_ft.text_frame
    tf_ft.word_wrap = True
    
    pft = tf_ft.paragraphs[0]
    pft.text = "22 Continuous NLP Feature Dimensions"
    pft.font.size = Pt(12)
    pft.font.bold = True
    pft.font.color.rgb = ACCENT_BLUE

    feat_list = [
        ("Sub-Word Character N-Grams", "char_trigram (35.6%), char_4gram (4.2%), char_bigram (3.0%) — OCR noise resilient"),
        ("Structural & Sequence Overlap", "ROUGE-L F1 (4.3%), ROUGE-1 (3.6%), ROUGE-2 (1.9%), LCS Ratio (3.1%)"),
        ("Pedagogical Syllabus Matching", "Keyword Coverage (5.8%), Model Containment Ratio (3.3%), Synonym Coverage (1.2%)"),
        ("Fuzzy Lexical & Edit Distance", "Levenshtein Ratio (4.6%), Jaccard Word (2.7%), Jaro-Winkler Similarity (2.1%)"),
        ("Information Retrieval Relevance", "BM25 Score (4.1%), TF-IDF Unigram+Bigram Cosine Similarity (1.8%)"),
        ("Translation & Grammar Metrics", "Modified BLEU-2 Score (3.6%), Lemmatized Token Jaccard (3.4%)"),
        ("Length & Vocabulary Density", "Logarithmic Length Adequacy (6.0%), Type-Token Ratio / Content Density (1.9%)"),
        ("Logic & Contradiction Check", "Negation Consistency & Polarity Alignment Penalty (0.3%)")
    ]
    for cat, desc in feat_list:
        p = tf_ft.add_paragraph()
        p.text = f"▸ {cat}: {desc}"
        p.font.size = Pt(8.8)
        p.font.color.rgb = TEXT_WHITE

    # Right: Stacking Regressor Architecture
    add_card(s7, 8.35, 1.7, 4.18, 5.2)
    box_st = s7.shapes.add_textbox(Inches(8.55), Inches(1.85), Inches(3.78), Inches(4.9))
    tf_st = box_st.text_frame
    tf_st.word_wrap = True
    
    pst = tf_st.paragraphs[0]
    pst.text = "Stacking Ensemble Architecture"
    pst.font.size = Pt(12)
    pst.font.bold = True
    pst.font.color.rgb = ACCENT_TEAL

    st_layers = [
        ("Level-0 Base Estimators:", ACCENT_GOLD),
        ("1. HistGradientBoosting", "Fast histogram binning capturing non-linear feature interactions."),
        ("2. ExtraTrees Regressor", "Extremely randomized trees reducing feature variance & overfitting."),
        ("3. Random Forest Regressor", "Bagged decision forest providing robust baseline bounds."),
        ("Level-1 Meta-Estimator:", ACCENT_GOLD),
        ("Ridge Meta-Regressor", "Regularized L2 linear blender producing final calibrated score ratio in [0.0, 1.0].")
    ]
    for h, d in st_layers:
        p = tf_st.add_paragraph()
        if d == "":
            p.text = f"\n{h}"
            p.font.size = Pt(10)
            p.font.bold = True
            p.font.color.rgb = ACCENT_GOLD
        else:
            p.text = f"• {h}: {d}"
            p.font.size = Pt(9)
            p.font.color.rgb = TEXT_WHITE

    # ─────────────────────────────────────────────────────────────────────────
    # SLIDE 8: 5 Specialized Evaluation Modes
    # ─────────────────────────────────────────────────────────────────────────
    s8 = add_blank_slide(DARK_BG)
    add_header(s8, "Five Specialized Academic Evaluation Modes")

    modes = [
        ("1. Typed Text Evaluation", ACCENT_BLUE, "Instant single-question evaluation. Features interactive rubric sliders for Semantic Meaning, Key Concepts, and Length."),
        ("2. Single Answer OCR + Studio", ACCENT_TEAL, "Upload single student handwritten photo/PDF. Includes Side-by-Side Verification Studio to inspect and edit extracted text."),
        ("3. Full Examination Booklet", ACCENT_IND, "Parses complete student booklets vs master model answer key. Automatically matches Q1, Q2, Q3... with custom per-question marks."),
        ("4. Class / Multi-Student Batch", ACCENT_GOLD, "Grades entire classroom submissions (1 to 50+ student PDFs) against 1 master paper. Computes class averages, pass rates, and grade distribution charts."),
        ("5. Manual Multi-Question Form", RGBColor(0xF4, 0x72, 0xB6), "Structured manual entry form for evaluating multi-question exam papers with individual max marks per question.")
    ]

    for idx, (m_title, m_color, m_desc) in enumerate(modes):
        y = 1.7 + idx * 1.05
        add_card(s8, 0.8, y, 11.73, 0.95)
        
        box = s8.shapes.add_textbox(Inches(1.05), Inches(y + 0.1), Inches(11.2), Inches(0.75))
        tf = box.text_frame
        tf.word_wrap = True
        
        p = tf.paragraphs[0]
        p.text = m_title
        p.font.size = Pt(12)
        p.font.bold = True
        p.font.color.rgb = m_color

        p2 = tf.add_paragraph()
        p2.text = m_desc
        p2.font.size = Pt(9.5)
        p2.font.color.rgb = TEXT_WHITE

    # ─────────────────────────────────────────────────────────────────────────
    # SLIDE 9: Results, Accuracy Benchmarks & Performance
    # ─────────────────────────────────────────────────────────────────────────
    s9 = add_blank_slide(DARK_BG)
    add_header(s9, "Empirical Validation & Model Accuracy Benchmarks")

    # 4 Stat Chips at Top
    stat_w = 2.76
    stat_gap = 0.23
    stats = [
        ("94.93%", "R² Scoring Accuracy", "(95.60% in 5-Fold CV)", ACCENT_TEAL),
        ("0.0525", "Mean Absolute Error", "(~0.52 marks on 10-pt scale)", ACCENT_BLUE),
        ("0.0742", "Root Mean Squared Error", "(Low variance outlier penalty)", ACCENT_IND),
        ("22", "Continuous NLP Signals", "(Expanded from 8 basic features)", ACCENT_GOLD)
    ]
    for idx, (val, label, sub, col_v) in enumerate(stats):
        sx = 0.8 + idx * (stat_w + stat_gap)
        add_card(s9, sx, 1.7, stat_w, 1.4)
        box = s9.shapes.add_textbox(Inches(sx + 0.1), Inches(1.78), Inches(stat_w - 0.2), Inches(1.2))
        tf = box.text_frame
        p = tf.paragraphs[0]
        p.text = val
        p.font.size = Pt(22)
        p.font.bold = True
        p.font.color.rgb = col_v
        p.alignment = PP_ALIGN.CENTER

        p2 = tf.add_paragraph()
        p2.text = label
        p2.font.size = Pt(10)
        p2.font.bold = True
        p2.font.color.rgb = TEXT_WHITE
        p2.alignment = PP_ALIGN.CENTER

        p3 = tf.add_paragraph()
        p3.text = sub
        p3.font.size = Pt(8)
        p3.font.color.rgb = TEXT_MUTED
        p3.alignment = PP_ALIGN.CENTER

    # Lower Two Cards: Benchmark Comparison & 5-Fold CV Table
    add_card(s9, 0.8, 3.3, 5.75, 3.6)
    box_l = s9.shapes.add_textbox(Inches(1.0), Inches(3.45), Inches(5.35), Inches(3.3))
    tf_l = box_l.text_frame
    tf_l.word_wrap = True
    
    pl = tf_l.paragraphs[0]
    pl.text = "Model Architecture Comparison (5-Fold CV)"
    pl.font.size = Pt(12)
    pl.font.bold = True
    pl.font.color.rgb = ACCENT_BLUE

    models_comp = [
        ("Stacking Ensemble (Current)", "MAE = 0.0505", "R² = 0.9560", ACCENT_TEAL),
        ("Voting Ensemble", "MAE = 0.0510", "R² = 0.9550", TEXT_WHITE),
        ("HistGradientBoosting", "MAE = 0.0509", "R² = 0.9544", TEXT_WHITE),
        ("ExtraTrees Regressor", "MAE = 0.0535", "R² = 0.9505", TEXT_WHITE),
        ("Gradient Boosting Regressor", "MAE = 0.0520", "R² = 0.9528", TEXT_WHITE),
        ("Random Forest Regressor", "MAE = 0.0524", "R² = 0.9488", TEXT_WHITE),
        ("Phase-1 Baseline Scorer", "MAE = 0.0615", "R² = 0.9197", TEXT_MUTED)
    ]
    for m_name, m_mae, m_r2, col in models_comp:
        p = tf_l.add_paragraph()
        p.text = f"• {m_name:<28} {m_mae} | {m_r2}"
        p.font.size = Pt(9.2)
        p.font.color.rgb = col

    # Right Card: Pedagogical Grading Rubric
    add_card(s9, 6.78, 3.3, 5.75, 3.6)
    box_r = s9.shapes.add_textbox(Inches(7.0), Inches(3.45), Inches(5.35), Inches(3.3))
    tf_r = box_r.text_frame
    tf_r.word_wrap = True
    
    pr = tf_r.paragraphs[0]
    pr.text = "Standard Grading Rubric & Feedback Mapping"
    pr.font.size = Pt(12)
    pr.font.bold = True
    pr.font.color.rgb = ACCENT_TEAL

    grades = [
        ("A+ (90% – 100%)", "Excellent — Outstanding, comprehensive, accurate conceptual depth."),
        ("A  (75% – 89%)", "Good — Strong answer demonstrating solid conceptual understanding."),
        ("B  (60% – 74%)", "Average — Covers basic concepts but lacks technical elaboration."),
        ("C  (40% – 59%)", "Below Average — Several core points or explanations missing."),
        ("D  (0% – 39%)", "Poor / Fail — Incomplete or unattempted response.")
    ]
    for g_range, g_desc in grades:
        p = tf_r.add_paragraph()
        p.text = f"▸ {g_range}: {g_desc}"
        p.font.size = Pt(9)
        p.font.color.rgb = TEXT_WHITE

    # ─────────────────────────────────────────────────────────────────────────
    # SLIDE 10: System Validation, Testing & Deliverables
    # ─────────────────────────────────────────────────────────────────────────
    s10 = add_blank_slide(DARK_BG)
    add_header(s10, "System Validation & Engineering Deliverables")

    v_cards = [
        ("Automated Test Suite Validation", ACCENT_BLUE, [
            ("19 Unit & Integration Tests (100% Passed)", "Covers exact match, synonym recognition, score monotonicity, negation penalty, edge-case answer lengths, booklet segmentation, and parallel class evaluation."),
            ("Robust Error & Edge-Case Handling", "Guaranteed 0 marks on blank answers; graceful OCR fallback when camera scans are blurred or low-density.")
        ]),
        ("Export & Reporting Artifacts", ACCENT_TEAL, [
            ("Printable A4 PDF Scorecards", "Vector PDF report cards generated via ReportLab including student details, score breakdown, radar charts, and pedagogical feedback."),
            ("Excel-Compatible CSV Gradebooks", "Instant export of entire classroom marksheets with student roll numbers, scores, grades, and pass/fail statuses.")
        ]),
        ("Teacher-in-the-Loop Human Verification", ACCENT_GOLD, [
            ("Live Side-by-Side Studio", "Teachers can inspect original handwriting alongside extracted OCR text with live in-place word editing prior to score computation."),
            ("Custom Rubric Criteria Tuning", "Teachers can adjust weightage sliders for Semantic Meaning, Key Concepts, and Length based on exam type.")
        ])
    ]

    for idx, (title, color, items) in enumerate(v_cards):
        x = 0.8 + idx * 3.98
        add_card(s10, x, 1.7, 3.75, 5.2)
        
        box = s10.shapes.add_textbox(Inches(x + 0.2), Inches(1.9), Inches(3.35), Inches(4.8))
        tf = box.text_frame
        tf.word_wrap = True
        
        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(13)
        p.font.bold = True
        p.font.color.rgb = color

        for h, d in items:
            p_h = tf.add_paragraph()
            p_h.text = f"\n▸ {h}"
            p_h.font.size = Pt(10.5)
            p_h.font.bold = True
            p_h.font.color.rgb = TEXT_WHITE
            
            p_d = tf.add_paragraph()
            p_d.text = d
            p_d.font.size = Pt(9.2)
            p_d.font.color.rgb = TEXT_MUTED

    # ─────────────────────────────────────────────────────────────────────────
    # SLIDE 11: Conclusion & Future Scope
    # ─────────────────────────────────────────────────────────────────────────
    s11 = add_blank_slide(DARK_BG)
    add_header(s11, "Conclusion & Future Roadmap")

    # Left: Project Summary
    add_card(s11, 0.8, 1.7, 5.65, 5.2)
    box_c = s11.shapes.add_textbox(Inches(1.05), Inches(1.9), Inches(5.15), Inches(4.8))
    tf_c = box_c.text_frame
    tf_c.word_wrap = True
    
    pc = tf_c.paragraphs[0]
    pc.text = "Key Project Achievements"
    pc.font.size = Pt(13)
    pc.font.bold = True
    pc.font.color.rgb = ACCENT_TEAL

    achievements = [
        ("End-to-End Operational Pipeline", "Successfully developed and verified complete workflow from raw document ingestion to A4 PDF scorecards."),
        ("High Scoring Accuracy (94.93%)", "22-dimensional feature space and Stacking Ensemble achieves R² = 0.9493 with average error < 0.52 marks."),
        ("Multi-Modal Evaluation", "Evaluates typed text, phone photographs, and multi-page PDF booklets seamlessly."),
        ("Zero Grader Fatigue & Instant Feedback", "Eliminates evaluation bottlenecks and provides actionable missing concept revision guidance to students.")
    ]
    for h, d in achievements:
        p = tf_c.add_paragraph()
        p.text = f"\n✓ {h}"
        p.font.size = Pt(10.5)
        p.font.bold = True
        p.font.color.rgb = TEXT_WHITE
        p_d = tf_c.add_paragraph()
        p_d.text = d
        p_d.font.size = Pt(9.2)
        p_d.font.color.rgb = TEXT_MUTED

    # Right: Future Scope & Q&A
    add_card(s11, 6.88, 1.7, 5.65, 5.2)
    box_f = s11.shapes.add_textbox(Inches(7.13), Inches(1.9), Inches(5.15), Inches(4.8))
    tf_f = box_f.text_frame
    tf_f.word_wrap = True
    
    pf = tf_f.paragraphs[0]
    pf.text = "Future Roadmap & Acknowledgments"
    pf.font.size = Pt(13)
    pf.font.bold = True
    pf.font.color.rgb = ACCENT_GOLD

    future = [
        ("Transformer LLM Fine-Tuning", "Fine-tuning lightweight domain-specific transformers (e.g. DeBERTa / MiniLM) for deep contextual semantics."),
        ("Mathematical Equations & Diagrams", "Integrating LaTeX OCR and Computer Vision contour models for scientific diagram evaluation."),
        ("Cloud LMS Integration", "Exporting grades directly into university LMS platforms (Moodle, Canvas, Google Classroom).")
    ]
    for h, d in future:
        p = tf_f.add_paragraph()
        p.text = f"\n▸ {h}"
        p.font.size = Pt(10)
        p.font.bold = True
        p.font.color.rgb = TEXT_WHITE
        p_d = tf_f.add_paragraph()
        p_d.text = d
        p_d.font.size = Pt(8.8)
        p_d.font.color.rgb = TEXT_MUTED

    # Thank you box at bottom of right card
    p_th = tf_f.add_paragraph()
    p_th.text = "\n\n🎓 Thank You! Questions & Discussion"
    p_th.font.size = Pt(12)
    p_th.font.bold = True
    p_th.font.color.rgb = ACCENT_BLUE
    p_th.alignment = PP_ALIGN.CENTER

    # Save Presentation
    output_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "EvalAI_Major_Project_Phase2_Presentation.pptx")
    prs.save(output_path)
    print(f"Presentation successfully created at: {output_path}")


if __name__ == '__main__':
    create_deck()
