"""
ocr.py
------
Optical Character Recognition (OCR) & Document Processing Engine.
Features:
  - Advanced Computer Vision enhancement (OpenCV deskew, shadow removal, adaptive binarization)
  - Multi-engine OCR support: Tesseract OCR (primary/industry-standard) + EasyOCR (fallback)
  - Multi-page PDF ingestion & page rendering (pypdfium2 / pypdf / PIL)
  - Automated Question-Answer header parsing (Q1, Ans 2, 3(a), etc.)
  - Line-level confidence and metadata extraction for side-by-side verification
"""

import os
import re
import io
import logging
import threading
import concurrent.futures
from PIL import Image
import numpy as np

# Suppress noisy logs
logging.getLogger('easyocr').setLevel(logging.WARNING)
logging.getLogger('torch').setLevel(logging.WARNING)

# Singletons
_easyocr_reader = None
_easyocr_available = None
_easyocr_lock = threading.Lock()

# Tesseract candidate paths (Windows standard locations)
_TESSERACT_CANDIDATES = [
    r'C:\Program Files\Tesseract-OCR\tesseract.exe',
    r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
    r'C:\Users\Lubhansh\AppData\Local\Programs\Tesseract-OCR\tesseract.exe',
    r'C:\tesseract\tesseract.exe',
    'tesseract',
]


# ─────────────────────────────────────────────────────────────────────
# EasyOCR Engine Helpers
# ─────────────────────────────────────────────────────────────────────

def _init_easyocr():
    """Lazily initialize EasyOCR reader (thread-safe)."""
    global _easyocr_reader, _easyocr_available
    if _easyocr_available is True:
        return _easyocr_reader, True
    if _easyocr_available is False:
        return None, False

    with _easyocr_lock:
        if _easyocr_available is True:
            return _easyocr_reader, True
        if _easyocr_available is False:
            return None, False

        # Low-memory hosts can skip loading EasyOCR/PyTorch entirely and use Tesseract only.
        if os.environ.get('UNIEVAL_DISABLE_EASYOCR', '').strip().lower() in ('1', 'true', 'yes'):
            _easyocr_available = False
            return None, False

        try:
            import easyocr
            _easyocr_reader = easyocr.Reader(['en'], gpu=False, verbose=False)
            _easyocr_available = True
            return _easyocr_reader, True
        except Exception:
            _easyocr_available = False
            return None, False


def is_easyocr_available() -> bool:
    _, ok = _init_easyocr()
    return ok


# ─────────────────────────────────────────────────────────────────────
# Tesseract Engine Helpers
# ─────────────────────────────────────────────────────────────────────

def _find_tesseract_path() -> str | None:
    for path in _TESSERACT_CANDIDATES:
        if path == 'tesseract':
            import shutil
            if shutil.which('tesseract'):
                return 'tesseract'
        elif os.path.exists(path):
            return path
    return None


def _setup_tesseract():
    try:
        import pytesseract
        tpath = _find_tesseract_path()
        if tpath:
            pytesseract.pytesseract.tesseract_cmd = tpath
        return pytesseract
    except ImportError:
        return None


def is_tesseract_available() -> bool:
    pt = _setup_tesseract()
    if pt is None:
        return False
    try:
        pt.get_tesseract_version()
        return True
    except Exception:
        return False


# ─────────────────────────────────────────────────────────────────────
# Image Preprocessing & CV Enhancement
# ─────────────────────────────────────────────────────────────────────

def preprocess_image_advanced(image_input) -> Image.Image:
    """
    Apply OpenCV enhancement (deskew, shadow removal, adaptive thresholding).
    Falls back gracefully to PIL filtering if OpenCV is unavailable.
    """
    try:
        from .cv_enhancer import enhance_answer_sheet
        return enhance_answer_sheet(image_input)
    except Exception:
        # Graceful PIL fallback
        if isinstance(image_input, str):
            img = Image.open(image_input)
        else:
            img = image_input

        if img.mode in ('RGBA', 'P'):
            img = img.convert('RGB')
        img = img.convert('L')

        from PIL import ImageFilter, ImageEnhance
        w, h = img.size
        if w < 800:
            scale = 800 / w
            img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
        img = ImageEnhance.Contrast(img).enhance(1.8)
        img = ImageEnhance.Brightness(img).enhance(1.05)
        img = img.filter(ImageFilter.SHARPEN)
        return img


# ─────────────────────────────────────────────────────────────────────
# PDF Page Extraction
# ─────────────────────────────────────────────────────────────────────

def convert_pdf_to_images(pdf_path: str) -> list[Image.Image]:
    """
    Convert a multi-page PDF into a list of PIL Images.
    Uses pypdfium2 (preferred) or pdf2image/pypdf fallback.
    """
    images = []
    # 1. Try pypdfium2 (fastest & high fidelity)
    try:
        import pypdfium2 as pdfium
        pdf = pdfium.PdfDocument(pdf_path)
        for page in pdf:
            pil_image = page.render(scale=2.0).to_pil()
            images.append(pil_image)
        if images:
            return images
    except Exception:
        pass

    # 2. Try pdf2image
    try:
        from pdf2image import convert_from_path
        images = convert_from_path(pdf_path, dpi=200)
        if images:
            return images
    except Exception:
        pass

    # 3. Try pypdf / PyMuPDF fallback
    try:
        import fitz  # PyMuPDF if installed
        doc = fitz.open(pdf_path)
        for page in doc:
            pix = page.get_pixmap(dpi=200)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            images.append(img)
        if images:
            return images
    except Exception:
        pass

    return images


def _normalize_q_id(qid: str) -> str:
    """Normalize question IDs like 'Q1', 'Q1(a)', '1(b)', 'Question 1a', 'Ans 2c.' to '1', '1A', '1B', '2C'."""
    if not qid:
        return ''
    # Collapse parentheses/spaces between digit and sub-part letter: '1 (a)' -> '1a'
    compact = re.sub(r'(\d+)\s*[\(\[]\s*([a-zA-Z])\s*[\)\]]', r'\1\2', str(qid))
    nums = re.findall(r'\d+[a-zA-Z]?', compact)
    return nums[0].upper() if nums else qid.strip().upper()


def extract_marks_from_text(text: str) -> tuple[float | None, str]:
    """
    Extract mark designations from a question header or line, such as:
      - '[5 Marks]', '(5 marks)', '[5M]', '(2m)', '[10 pts]', '(Marks: 5)', '[Max Marks: 10]', '[5]'
    Returns (detected_marks, cleaned_text_without_marks_badge).
    """
    if not text:
        return None, ""

    patterns = [
        # Explicit label: (Marks: 5) or [Max Marks: 10] or Marks: 5
        r'[\(\[]?\s*(?:max[\s_\-]*)?marks?\s*[:=]\s*(\d+(?:\.\d+)?)\s*(?:marks?|pts?|points?)?\s*[\)\]]?',
        # Bracketed with marks unit: [5 Marks], (5 marks), [5M], (2m), [10 pts], (10 points)
        r'[\(\[]\s*(\d+(?:\.\d+)?)\s*(?:marks?|m|pts?|points?)\s*[\)\]]',
        # Suffix mark notation: -- 5 marks, - 5 Marks, : 5 marks
        r'(?:[\-–:]\s*)(\d+(?:\.\d+)?)\s*(?:marks?|pts?|points?)\s*$',
        # Trailing bracketed number: e.g. [5], (10) at end of question
        r'[\(\[]\s*(\d+(?:\.\d+)?)\s*[\)\]]\s*$',
    ]

    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            try:
                marks_val = float(m.group(1))
                if 0 < marks_val <= 100:
                    cleaned = re.sub(pat, '', text, flags=re.IGNORECASE).strip()
                    cleaned = re.sub(r'\s+', ' ', cleaned).strip(' -:–')
                    return marks_val, cleaned
            except (ValueError, IndexError):
                pass

    return None, text.strip()


def _extract_section_marks(line: str) -> float | None:
    """
    Detect section-level marks declarations like:
      - 'Part II: Short Answer Questions (2 Marks Each)'
      - 'Section B: [5 Marks each]'
      - 'Part A (1 mark each)'
      - 'Section C (10 Marks Per Question)'
    """
    sec_pat = re.compile(
        r'(?:part|section|group)\s*[a-zA-Z0-9ivxlcdm\s\:\-]+?[\(\[]?\s*(\d+(?:\.\d+)?)\s*(?:marks?|m|pts?|points?)\s*(?:each|per\s*question)?\s*[\)\]]?',
        re.IGNORECASE
    )
    m = sec_pat.search(line)
    if m:
        try:
            val = float(m.group(1))
            if 0 < val <= 100:
                return val
        except (ValueError, IndexError):
            pass
    return None


def parse_qa_segments(text: str) -> list[dict]:
    """
    Robustly detect Question and Answer headers in model keys and student answer sheets.
    Handles variable marks per question, section-level marks headers, and formats like:
      - 'Q1. Explain ... [5 Marks]', 'Question 2 (2 Marks):', 'Q 21)'
      - 'Ans 1:', 'Answer 2(a)', 'Ans: 21'
      - '1.', '2)', '21 -', '21:'
      - '21,Short_Answer,"..."' (CSV formatted key)
      - Strips page separator banners ('--- Page X ---')
    """
    if not text:
        return []

    # Clean out page noise while preserving line structure
    cleaned_lines = []
    for line in text.split('\n'):
        l = line.strip()
        if not l:
            continue
        # Remove page banners like '--- Page 1 ---' and scanner watermarks
        if re.match(r'^---+\s*page\s*\d+\s*---+$', l, re.IGNORECASE):
            continue
        if re.match(r'^scanned\s+by\s+.*camera\s+scanner$', l, re.IGNORECASE):
            continue
        cleaned_lines.append(l)

    segments = []
    current_q_num = None
    current_q_title = None
    current_lines = []
    current_q_marks = None
    active_section_marks = None

    # Comprehensive regex pattern matching any question/answer prefix including sub-questions like 1(a), 1a), 1], Q2(b)
    header_pattern = re.compile(
        r'^(?:'
        r'(?:q(?:uestion)?|ans(?:wer)?|sec(?:tion)?\s*[a-zA-Z]?\s*q?)\s*[\.:#\-\)\]]?\s*(\d+\s*(?:\([a-zA-Z]\)|[a-zA-Z])?)'
        r'|(\d+\s*\([a-zA-Z]\))\s*[\.\)\:\-\>\]]?'
        r'|(\d+[a-zA-Z])\s*[\.\)\:\-\>\]]'
        r'|(\d+)\s*[\.\)\:\-\>\]]\s*'
        r'|(\d+)\s*,\s*(?:short_answer|long_answer|mcq)?\s*,\s*\"?'
        r'|\((\d+)\)\s*'
        r')',
        re.IGNORECASE
    )

    def _flush_segment():
        if current_lines:
            content = ' '.join(current_lines).strip()
            if content:
                nid = _normalize_q_id(str(current_q_num)) if current_q_num is not None else '1'
                # Merge if opening lead-in text belongs to Q1 and Q1 appears immediately after
                if segments and segments[-1]['norm_id'] == nid:
                    segments[-1]['text'] = f"{segments[-1]['text']} {content}".strip()
                else:
                    segments.append({
                        'question_id': f"Q{nid}",
                        'norm_id': nid,
                        'question_title': current_q_title or f"Question {nid}",
                        'text': content,
                        'max_marks': current_q_marks if current_q_marks is not None else active_section_marks
                    })

    for line in cleaned_lines:
        sec_marks = _extract_section_marks(line)
        if sec_marks is not None:
            active_section_marks = sec_marks

        # Check if line is a section banner or metadata header
        is_section_or_meta = bool(re.match(
            r'^(?:part|section|group|module|unit|instructions?|general\s*instructions?|total\s*marks?|maximum\s*marks?|max\s*marks?|time\s*:)\b',
            line, re.IGNORECASE
        ))

        if is_section_or_meta:
            _flush_segment()
            current_lines = []
            current_q_num = None
            current_q_title = None
            current_q_marks = None
            continue

        match = header_pattern.match(line)
        if match:
            # Save previous segment
            _flush_segment()
            current_lines = []
            current_q_marks = None
            current_q_title = None

            # Extract question number
            matched_num = (
                match.group(1) or match.group(2) or match.group(3)
                or match.group(4) or match.group(5) or match.group(6)
            )
            current_q_num = _normalize_q_id(matched_num) if matched_num else str(len(segments) + 1)

            rest = line[match.end():].strip(" \"'\t.:#)->")
            if rest:
                detected_m, cleaned_rest = extract_marks_from_text(rest)
                if detected_m is not None:
                    current_q_marks = detected_m
                if cleaned_rest:
                    current_q_title = cleaned_rest[:160]
                    current_lines.append(cleaned_rest)
        else:
            detected_m, cleaned_line = extract_marks_from_text(line)
            if detected_m is not None and current_q_marks is None:
                current_q_marks = detected_m

            if current_q_num is not None:
                current_lines.append(cleaned_line)
            else:
                current_lines.append(cleaned_line)

    if current_lines:
        content = ' '.join(current_lines).strip(' "\'')
        if content:
            q_id = current_q_num if current_q_num is not None else str(len(segments) + 1)
            nid = _normalize_q_id(str(q_id))
            segments.append({
                'question_id': f"Q{nid}",
                'norm_id': nid,
                'question_title': current_q_title or f"Question {nid}",
                'text': content,
                'max_marks': current_q_marks if current_q_marks is not None else active_section_marks
            })

    # If no headers detected, check the whole text for marks
    if not segments and text.strip():
        det_m, cleaned_all = extract_marks_from_text(text.strip())
        segments.append({
            'question_id': 'Q1',
            'norm_id': '1',
            'question_title': 'Question 1',
            'text': cleaned_all,
            'max_marks': det_m if det_m is not None else active_section_marks
        })

    return segments


def parse_model_answer_segments(text: str) -> list[dict]:
    """Parse model keys without splitting numbered lists inside answer bodies."""
    if not text:
        return []

    question_cue = re.compile(
        r'^(?:explain|what|define|describe|discuss|write|list|how|state|compare|'
        r'differentiate|illustrate|give|mention|why|when|which|enumerate|elaborate|'
        r'analy[sz]e|summari[sz]e|distinguish|identify|trace|outline|briefly)\b',
        re.IGNORECASE
    )
    numbered_line = re.compile(r'^(\s*)(\d{1,3}(?:\s*\([a-zA-Z]\)|[a-zA-Z])?)\s*([.)\-:])\s+(.+?)\s*$')
    filtered_lines = []

    for line in text.splitlines():
        match = numbered_line.match(line)
        if not match:
            filtered_lines.append(line)
            continue

        indent, number, separator, remainder = match.groups()
        norm_num = _normalize_q_id(number)
        has_subpart = bool(re.search(r'[a-zA-Z]', norm_num))
        cleaned_remainder = extract_marks_from_text(remainder)[1]
        title_like = (
            len(cleaned_remainder) <= 100
            and ':' not in cleaned_remainder
            and ';' not in cleaned_remainder
            and not re.search(r'[.!]$', cleaned_remainder)
        )
        is_question = has_subpart or bool(question_cue.match(cleaned_remainder)) or cleaned_remainder.endswith('?') or title_like

        if is_question:
            filtered_lines.append(f'{indent}Q{norm_num}. {remainder}')
        else:
            # Preserve the list number without triggering the generic header parser.
            filtered_lines.append(f'{indent}__MODEL_LIST_ITEM_{number}__ {remainder}')

    segments = parse_qa_segments('\n'.join(filtered_lines))
    for segment in segments:
        segment['text'] = re.sub(
            r'__MODEL_LIST_ITEM_(\d+)__', r'\1.', segment['text']
        )
    return segments


def _parse_custom_marks_map(custom_marks) -> dict:
    """
    Parse various custom marks input formats into a normalized dict:
      - dict: {"Q1": 2, "Q2": 5} or {"1": 2.0, "2": 5.0}
      - JSON string: '{"1": 2, "2": 5}'
      - comma/semicolon string: "2, 2, 5, 5, 10" or "Q1:2, Q2:5, Q3:10" or "1:2, 2:5"
      - list: [2, 2, 5, 5, 10]
    """
    if not custom_marks:
        return {}

    if isinstance(custom_marks, str):
        s = custom_marks.strip()
        if s.startswith('{') and s.endswith('}'):
            try:
                import json
                custom_marks = json.loads(s)
            except Exception:
                custom_marks = {}
        elif ':' in s or ',' in s or ';' in s or '=' in s:
            result = {}
            parts = re.split(r'[,;\n]+', s)
            for idx, part in enumerate(parts, 1):
                part = part.strip()
                if not part:
                    continue
                if ':' in part:
                    k, v = part.split(':', 1)
                    try:
                        result[_normalize_q_id(k.strip())] = float(v.strip())
                    except ValueError:
                        pass
                elif '=' in part:
                    k, v = part.split('=', 1)
                    try:
                        result[_normalize_q_id(k.strip())] = float(v.strip())
                    except ValueError:
                        pass
                else:
                    try:
                        result[str(idx)] = float(part)
                    except ValueError:
                        pass
            return result
        else:
            try:
                val = float(s)
                return {'*': val}
            except ValueError:
                pass

    if isinstance(custom_marks, dict):
        return {_normalize_q_id(str(k)): float(v) for k, v in custom_marks.items() if v is not None}
    elif isinstance(custom_marks, (list, tuple)):
        return {str(idx + 1): float(v) for idx, v in enumerate(custom_marks) if v is not None}

    return {}


def extract_booklet_cover_metadata(text: str) -> dict:
    """Best-effort extraction of student name and USN/Roll No. from scanned cover pages."""
    meta = {'student_name': '', 'roll_no': ''}
    if not text:
        return meta
    head = text[:2500]
    m_name = re.search(r"student'?s?[ \t]*name[ \t]*[:\-|]+[ \t]*([A-Za-z][A-Za-z \.]{2,40})", head, re.IGNORECASE)
    if m_name:
        cand = re.sub(r'[ \t]+', ' ', m_name.group(1)).strip(' .:-_|')
        cand_lower = cand.lower()
        if cand and not any(bad in cand_lower for bad in ('signature', 'university', 'seat', 'subject', 'roll', 'faculty', 'marks')):
            meta['student_name'] = cand
    m_usn = re.search(r'(?:university[ \t]*seat[ \t]*no\.?|usn|roll[ \t]*no\.?)[ \t]*[:\-|]+[ \t]*([A-Za-z0-9]{4,16})', head, re.IGNORECASE)
    if m_usn:
        cand_roll = m_usn.group(1).strip().upper()
        if any(c.isdigit() for c in cand_roll):
            meta['roll_no'] = cand_roll
    if not meta['roll_no']:
        m_vtu = re.search(r'\b(1[A-Z]{2}\d{2}[A-Z]{2}\d{3}|[A-Z]{2,4}\d{2,4}[A-Z]{0,3}\d{2,4})\b', head, re.IGNORECASE)
        if m_vtu:
            meta['roll_no'] = m_vtu.group(1).upper()
    return meta


def filter_booklet_answer_body(text: str) -> str:
    """
    Remove cover/marks-table pages and printed top-of-page booklet headers so the
    complete student written answer across all answer pages is returned cleanly.
    """
    if not text or not re.search(r'---+\s*page\s+\d+\s*---+', text, re.IGNORECASE):
        return text or ''

    pages = re.split(r'---+\s*page\s+\d+\s*---+', text, flags=re.IGNORECASE)
    answer_pages = []
    administrative_terms = (
        "student's name", "student name", "university seat no", "subject name",
        "faculty name", "maximum marks", "marks obtained", "final internal marks",
        "midsemexam", "blue book", "main question", "sub question",
        "total cie marks", "total marks obtained", "pg program", "ug / pg program"
    )

    for page in pages:
        page_text = page.strip()
        if len(page_text.split()) < 6:
            continue
        page_lower = page_text.lower()
        has_institution_header = (
            'nitte' in page_lower
            and ('institute' in page_lower or 'meenakshi' in page_lower)
        )
        has_form_fields = any(
            term in page_lower
            for term in ("student", "subject", "marks", "signature", "seat no", "blue book", "faculty")
        )
        if (
            sum(term in page_lower for term in administrative_terms) >= 2
            or (has_institution_header and has_form_fields)
        ):
            continue

        cleaned_page_lines = []
        for l_idx, raw_line in enumerate(page_text.splitlines()):
            s_line = raw_line.strip()
            if not s_line:
                continue
            if l_idx < 4:
                if re.fullmatch(r'0?\d{1,2}', s_line):
                    continue
                if re.match(r'^(?:nitte|m[a-z]?se[\-\s]*[i12]?|unite)\b.*$', s_line, re.IGNORECASE) and len(s_line.split()) <= 6:
                    continue
                if l_idx < 2 and re.match(r'^[A-Za-z\s\.]{0,18}\b0\d\b', s_line) and len(s_line.split()) <= 5:
                    continue
                if re.fullmatch(r'\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4}', s_line):
                    continue
            cleaned_page_lines.append(raw_line)

        cleaned_page = '\n'.join(cleaned_page_lines).strip()
        if cleaned_page:
            answer_pages.append(cleaned_page)

    return '\n\n'.join(answer_pages) if answer_pages else text


def parse_student_booklet_segments(text: str) -> list[dict]:
    """
    Filter administrative cover/marks-summary pages, strip Blue Book page-header numbers,
    and segment handwritten student answers cleanly across all pages.
    """
    filtered_text = filter_booklet_answer_body(text)
    return parse_qa_segments(filtered_text)


def align_and_match_booklets(
    model_text_or_segments,
    student_text_or_segments,
    default_max_marks: float = 10.0,
    custom_marks_map: dict | list | str = None
) -> list[dict]:
    """
    Align questions from the Model Answer booklet with the Student Answer booklet.
    Maps Q1 -> Ans 1, Q2 -> Ans 2, handling unattempted or rearranged answers.
    Supports variable marks per question via:
      1. custom_marks_map (highest priority)
      2. auto-detected marks in question paper segments (e.g. '[5 Marks]', 'Part II (2 Marks Each)')
      3. default_max_marks (fallback)
    """
    if isinstance(model_text_or_segments, str):
        model_segments = parse_model_answer_segments(model_text_or_segments)
    else:
        model_segments = model_text_or_segments or []

    if isinstance(student_text_or_segments, str):
        student_segments = parse_student_booklet_segments(student_text_or_segments)
    else:
        student_segments = student_text_or_segments or []

    marks_map = _parse_custom_marks_map(custom_marks_map)
    default_m = float(marks_map.get('*', default_max_marks))

    # Index student answers by normalized ID
    student_map = {}
    for s in student_segments:
        nid = _normalize_q_id(s.get('norm_id') or s.get('question_id', ''))
        student_map[nid] = s.get('text', '')

    aligned_questions = []
    matched_student_ids = set()

    # Align each model question
    for idx, m in enumerate(model_segments, 1):
        raw_id = m.get('question_id', f'Q{idx}')
        nid = _normalize_q_id(m.get('norm_id') or raw_id)
        m_text = m.get('text', '')

        s_text = student_map.get(nid, '')
        if nid in student_map:
            matched_student_ids.add(nid)
        elif str(idx) in student_map and str(idx) not in matched_student_ids:
            s_text = student_map[str(idx)]
            matched_student_ids.add(str(idx))

        # Determine individual max marks for this question
        q_max_marks = default_m
        if nid in marks_map:
            q_max_marks = float(marks_map[nid])
        elif str(idx) in marks_map:
            q_max_marks = float(marks_map[str(idx)])
        elif m.get('max_marks') is not None:
            q_max_marks = float(m['max_marks'])

        q_title = m.get('question_title') or raw_id
        if q_title and q_title != raw_id and not q_title.startswith(raw_id):
            display_q = f"{raw_id}: {q_title}"
        else:
            display_q = raw_id

        aligned_questions.append({
            'question_id': raw_id,
            'question': display_q,
            'model_answer': m_text,
            'student_answer': s_text,
            'max_marks': q_max_marks,
            'is_unattempted': not bool(s_text.strip())
        })

    # Include any extra questions written by student not in model key
    for s in student_segments:
        nid = _normalize_q_id(s.get('norm_id') or s.get('question_id', ''))
        if nid not in matched_student_ids and s.get('text', '').strip():
            extra_marks = default_m
            if nid in marks_map:
                extra_marks = float(marks_map[nid])
            elif s.get('max_marks') is not None:
                extra_marks = float(s['max_marks'])

            aligned_questions.append({
                'question_id': s.get('question_id', f'Extra Q{nid}'),
                'question': s.get('question_id', f'Extra Q{nid}'),
                'model_answer': '',
                'student_answer': s.get('text', ''),
                'max_marks': extra_marks,
                'is_unattempted': False
            })

    return aligned_questions


def parse_question_paper_schema(model_text: str, default_max_marks: float = 10.0, custom_marks_map=None) -> list[dict]:
    """
    Parse a Model Answer Paper or Question Paper into a structured list of questions
    with their detected marks for previewing and interactive UI editing.
    """
    segments = parse_model_answer_segments(model_text)
    marks_map = _parse_custom_marks_map(custom_marks_map)
    default_m = float(marks_map.get('*', default_max_marks))

    schema = []
    for idx, s in enumerate(segments, 1):
        raw_id = s.get('question_id', f'Q{idx}')
        nid = _normalize_q_id(s.get('norm_id') or raw_id)
        
        m_val = default_m
        if nid in marks_map:
            m_val = float(marks_map[nid])
        elif str(idx) in marks_map:
            m_val = float(marks_map[str(idx)])
        elif s.get('max_marks') is not None:
            m_val = float(s['max_marks'])

        snippet = s.get('text', '')
        if len(snippet) > 80:
            snippet = snippet[:77] + '...'

        schema.append({
            'question_id': raw_id,
            'norm_id': nid,
            'question_index': idx,
            'preview_text': snippet,
            'full_text': s.get('text', ''),
            'max_marks': m_val,
            'detected_from_paper': s.get('max_marks') is not None
        })

    return schema


# ─────────────────────────────────────────────────────────────────────
# OCR Execution Methods
# ─────────────────────────────────────────────────────────────────────

def _extract_with_tesseract(image: Image.Image) -> dict:
    pt = _setup_tesseract()
    if pt is None:
        return {'success': False, 'text': '', 'confidence': 0.0, 'error': 'Tesseract not configured.'}

    try:
        custom_config = r'--oem 3 --psm 6'
        ocr_data = pt.image_to_data(image, config=custom_config, output_type=pt.Output.DICT)

        lines = {}
        confidences = []
        for i, word in enumerate(ocr_data['text']):
            conf = int(ocr_data['conf'][i])
            word = word.strip()
            if conf > 20 and word:
                line_key = (
                    ocr_data['block_num'][i],
                    ocr_data['par_num'][i],
                    ocr_data['line_num'][i]
                )
                lines.setdefault(line_key, []).append(word)
                confidences.append(conf)

        extracted_lines = [' '.join(words) for words in lines.values()]
        extracted = '\n'.join(extracted_lines).strip()
        word_count = sum(len(words) for words in lines.values())
        avg_conf = round(sum(confidences) / len(confidences), 1) if confidences else 0.0

        return {
            'success': True,
            'text': extracted,
            'confidence': avg_conf,
            'word_count': word_count,
            'engine': 'Tesseract OCR'
        }
    except Exception as e:
        return {'success': False, 'text': '', 'confidence': 0.0, 'error': str(e)}


def _extract_with_easyocr(image: Image.Image) -> dict:
    reader, ok = _init_easyocr()
    if not ok:
        return {'success': False, 'text': '', 'confidence': 0.0, 'error': 'EasyOCR not available.'}

    try:
        img_arr = np.array(image.convert('L')) if image.mode != 'L' else np.array(image)
        results = reader.readtext(
            img_arr,
            detail=1,
            paragraph=False,
            width_ths=0.75,
            add_margin=0.05
        )

        # Group boxes by Y-coordinate rows so question headers and multi-line answers stay intact
        items = []
        confidences = []
        for (bbox, text, conf) in results:
            text = text.strip()
            if text and conf >= 0.18:
                y_center = sum(pt[1] for pt in bbox) / 4.0
                x_left = min(pt[0] for pt in bbox)
                h_box = max(pt[1] for pt in bbox) - min(pt[1] for pt in bbox)
                items.append((y_center, x_left, h_box, text))
                confidences.append(conf * 100)

        items.sort(key=lambda t: (t[0], t[1]))
        lines_out = []
        current_line = []
        prev_y = None
        row_tol = max(14.0, (sum(i[2] for i in items) / len(items) * 0.65) if items else 18.0)

        for y_c, x_l, _hb, txt in items:
            if prev_y is None or abs(y_c - prev_y) <= row_tol:
                current_line.append((x_l, txt))
                prev_y = y_c if prev_y is None else (prev_y * 0.6 + y_c * 0.4)
            else:
                current_line.sort(key=lambda p: p[0])
                lines_out.append(' '.join(p[1] for p in current_line))
                current_line = [(x_l, txt)]
                prev_y = y_c

        if current_line:
            current_line.sort(key=lambda p: p[0])
            lines_out.append(' '.join(p[1] for p in current_line))

        extracted = '\n'.join(lines_out).strip()
        word_count = len(extracted.split())
        avg_conf = round(sum(confidences) / len(confidences), 1) if confidences else 0.0

        return {
            'success': bool(extracted),
            'text': extracted,
            'confidence': avg_conf,
            'word_count': word_count,
            'engine': 'EasyOCR (Deep Learning)'
        }
    except Exception as e:
        return {'success': False, 'text': '', 'confidence': 0.0, 'error': str(e)}


def _ocr_readability_score(text: str) -> float:
    """Estimate how readable/coherent extracted OCR text is for engine arbitration."""
    if not text or not text.strip():
        return 0.0
    tokens = re.findall(r'[A-Za-z]+', text)
    good = [t for t in tokens if len(t) >= 3]
    # Penalize mid-word mixed-case OCR gibberish like 'vnStructene' or 'UnStrudved'
    weird_caps = [t for t in good if re.search(r'[a-z][A-Z]', t)]
    mixed = [t for t in good if not (len(t) <= 4 and t.isupper()) and t not in weird_caps]
    total = max(1, len(text.split()))
    return len(mixed) * 2.0 + len(good) - len(weird_caps) * 2.5 - (total - len(tokens)) * 0.5


def _clean_ocr_noise_lines(text: str) -> str:
    """Remove symbol/punctuation OCR artifacts while preserving genuine handwritten words/numbers."""
    if not text:
        return ''
    out = []
    for line in text.splitlines():
        s = line.strip()
        if not s:
            continue
        # Strip stray OCR currency/copyright symbols and isolated pipe/tilde/em-dash tokens
        s = re.sub(r'[©¢®™§°¬±£¥~|—]', ' ', s)
        s = re.sub(r'(?:^|\s)[><=@^]+(?=\s|$)', ' ', s)
        s = re.sub(r'\s+', ' ', s).strip()
        if not s:
            continue
        alpha_digits = re.findall(r'[A-Za-z0-9]', s)
        # Drop lines that are almost pure punctuation noise like "; > . '"
        if len(alpha_digits) <= 1 and len(s) >= 2:
            continue
        out.append(s)
    return '\n'.join(out)


def _choose_best_ocr(enhanced_pil: Image.Image) -> dict:
    """Run Tesseract and (if handwritten / low readability and EasyOCR is available) compare with EasyOCR."""
    res_tess = _extract_with_tesseract(enhanced_pil) if is_tesseract_available() else None
    tess_txt = _clean_ocr_noise_lines(res_tess.get('text', '')) if res_tess else ''
    tess_conf = res_tess.get('confidence', 0.0) if res_tess else 0.0
    tess_read = _ocr_readability_score(tess_txt)

    if res_tess and res_tess.get('success') and tess_txt:
        res_tess['text'] = tess_txt
        res_tess['word_count'] = len(tess_txt.split())

    # If Tesseract looks shaky (typical of cursive handwriting), also run EasyOCR when available
    need_easy = (
        not res_tess
        or not res_tess.get('success')
        or not tess_txt
        or tess_conf < 78.0
        or tess_read < 45.0
    )
    if need_easy and is_easyocr_available():
        res_easy = _extract_with_easyocr(enhanced_pil)
        easy_txt = _clean_ocr_noise_lines(res_easy.get('text', '')) if res_easy else ''
        easy_read = _ocr_readability_score(easy_txt)
        easy_conf = res_easy.get('confidence', 0.0) if res_easy else 0.0
        if res_easy and res_easy.get('success') and easy_txt:
            res_easy['text'] = easy_txt
            res_easy['word_count'] = len(easy_txt.split())
            if (
                not res_tess
                or not res_tess.get('success')
                or easy_read >= tess_read * 0.90
                or easy_conf > tess_conf + 4.0
            ):
                return res_easy

    if res_tess and res_tess.get('success'):
        return res_tess
    return {
        'success': False,
        'text': '',
        'confidence': 0.0,
        'error': 'No OCR engine could extract readable text.'
    }


def extract_booklet_page_previews(file_path: str, max_pages: int = 8) -> list[dict]:
    """
    Generate upright JPEG data-URL previews of uploaded answer sheet pages so faculty
    can inspect handwritten diagrams and answers side-by-side in the evaluation modal.
    """
    import base64
    ext = os.path.splitext(file_path)[1].lower()
    previews = []
    try:
        from .cv_enhancer import orient_image_for_preview
        images = []
        if ext == '.pdf':
            images = convert_pdf_to_images(file_path)[:max_pages]
        elif ext in ('.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.webp'):
            images = [Image.open(file_path)]

        for p_idx, img in enumerate(images, 1):
            try:
                oriented = orient_image_for_preview(img, max_dim=950)
                buf = io.BytesIO()
                oriented.save(buf, format='JPEG', quality=74)
                b64 = base64.b64encode(buf.getvalue()).decode('utf-8')
                previews.append({'page': p_idx, 'image': f"data:image/jpeg;base64,{b64}"})
            except Exception:
                continue
    except Exception:
        pass
    return previews


# ─────────────────────────────────────────────────────────────────────
# Document Ingestion: Word, Excel, OMR, PDF, and Images
# ─────────────────────────────────────────────────────────────────────

def extract_text_from_docx(file_path: str) -> dict:
    """
    Extract text, structured tables, and question-answer pairs from Word (.docx / .doc) documents.
    """
    try:
        import docx
        doc = docx.Document(file_path)
        extracted_parts = []
        
        # 1. Extract paragraphs
        for p in doc.paragraphs:
            text = p.text.strip()
            if text:
                extracted_parts.append(text)
                
        # 2. Extract tables (handles structured Q&A / Rubrics)
        for table in doc.tables:
            if not table.rows:
                continue
            
            headers = [cell.text.strip().lower() for cell in table.rows[0].cells]
            
            q_col = -1
            ans_col = -1
            marks_col = -1
            q_num_col = -1
            
            for idx, h in enumerate(headers):
                if any(k in h for k in ['q.no', 'q no', 'question no', 'question_id', 'qno', 'item', 's.no']):
                    q_num_col = idx
                elif any(k in h for k in ['question', 'problem', 'prompt']):
                    q_col = idx
                elif any(k in h for k in ['model answer', 'answer key', 'student answer', 'answer', 'key', 'response']):
                    ans_col = idx
                elif any(k in h for k in ['mark', 'score', 'weightage', 'points', 'pts']):
                    marks_col = idx

            is_structured_qa = (q_col >= 0 or ans_col >= 0)
            start_row = 1 if is_structured_qa else 0
            
            for row in table.rows[start_row:]:
                cells = [c.text.strip() for c in row.cells]
                if not any(cells):
                    continue
                
                if is_structured_qa:
                    q_num = cells[q_num_col] if q_num_col >= 0 and q_num_col < len(cells) else ""
                    q_txt = cells[q_col] if q_col >= 0 and q_col < len(cells) else ""
                    ans_txt = cells[ans_col] if ans_col >= 0 and ans_col < len(cells) else ""
                    m_txt = cells[marks_col] if marks_col >= 0 and marks_col < len(cells) else ""
                    
                    line_prefix = f"Q{q_num}." if q_num and not q_num.lower().startswith('q') else (q_num or "Question:")
                    marks_tag = f" [{m_txt} Marks]" if m_txt else ""
                    
                    if q_txt and ans_txt:
                        extracted_parts.append(f"{line_prefix} {q_txt}{marks_tag}\nAnswer: {ans_txt}")
                    elif q_txt:
                        extracted_parts.append(f"{line_prefix} {q_txt}{marks_tag}")
                    elif ans_txt:
                        extracted_parts.append(f"{line_prefix} {ans_txt}{marks_tag}")
                    else:
                        extracted_parts.append(' | '.join(filter(None, cells)))
                else:
                    extracted_parts.append(' | '.join(filter(None, cells)))

        combined_text = '\n\n'.join(extracted_parts).strip()
        word_count = len(combined_text.split())
        
        return {
            'success': True if combined_text else False,
            'text': combined_text,
            'confidence': 100.0,
            'word_count': word_count,
            'page_count': max(1, len(extracted_parts) // 10),
            'segments': parse_qa_segments(combined_text),
            'engine': 'Microsoft Word Parser (DOCX)'
        }
    except Exception as e:
        return {'success': False, 'text': '', 'confidence': 0.0, 'error': f'Failed to parse Word document: {str(e)}'}


def extract_text_from_excel(file_path: str) -> dict:
    """
    Extract structured Q&A, answer keys, student responses, and OMR tables from Excel (.xlsx/.xls) or CSV files.
    """
    ext = os.path.splitext(file_path)[1].lower()
    raw_rows = []
    
    try:
        if ext == '.csv':
            import csv
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                sample = f.read(2048)
                f.seek(0)
                try:
                    dialect = csv.Sniffer().sniff(sample)
                    reader = csv.reader(f, dialect)
                except Exception:
                    reader = csv.reader(f)
                raw_rows = [row for row in reader if any(c.strip() for c in row)]
        else:
            import openpyxl
            wb = openpyxl.load_workbook(file_path, data_only=True)
            sheet = wb.active
            for row in sheet.iter_rows(values_only=True):
                str_row = [str(c).strip() if c is not None else "" for c in row]
                if any(str_row):
                    raw_rows.append(str_row)
                    
        if not raw_rows:
            return {'success': False, 'text': '', 'confidence': 0.0, 'error': 'Spreadsheet is empty.'}

        header_row = [str(c).strip().lower() for c in raw_rows[0]]
        
        q_col = -1
        q_num_col = -1
        ans_col = -1
        marks_col = -1
        option_col = -1
        
        for idx, h in enumerate(header_row):
            if any(k in h for k in ['q.no', 'q_no', 'qno', 'question_id', 'id', 'item', 'sno', 's.no']):
                q_num_col = idx
            elif any(k in h for k in ['question', 'problem', 'question_text', 'prompt']):
                q_col = idx
            elif any(k in h for k in ['model_answer', 'answer_key', 'student_answer', 'model_ans', 'student_ans', 'answer', 'key', 'response']):
                ans_col = idx
            elif any(k in h for k in ['mark', 'marks', 'max_marks', 'weightage', 'points', 'score']):
                marks_col = idx
            elif any(k in h for k in ['option', 'choice', 'selected_option', 'bubble']):
                option_col = idx

        is_tabular_qa = (q_num_col >= 0 or q_col >= 0 or ans_col >= 0 or option_col >= 0)
        start_row = 1 if (is_tabular_qa and len(raw_rows) > 1) else 0

        extracted_parts = []
        
        for r_idx, row in enumerate(raw_rows[start_row:], start=1):
            cells = [str(c).strip() for c in row]
            if not any(cells):
                continue
                
            if is_tabular_qa:
                q_num = cells[q_num_col] if q_num_col >= 0 and q_num_col < len(cells) else str(r_idx)
                q_txt = cells[q_col] if q_col >= 0 and q_col < len(cells) else ""
                ans_txt = cells[ans_col] if ans_col >= 0 and ans_col < len(cells) else ""
                opt_txt = cells[option_col] if option_col >= 0 and option_col < len(cells) else ""
                m_txt = cells[marks_col] if marks_col >= 0 and marks_col < len(cells) else ""
                
                q_id = f"Q{q_num}" if not str(q_num).lower().startswith('q') else str(q_num)
                marks_tag = f" [{m_txt} Marks]" if m_txt else ""
                final_ans = ans_txt or (f"Option {opt_txt}" if opt_txt else "")
                
                if q_txt and final_ans:
                    extracted_parts.append(f"{q_id}. {q_txt}{marks_tag}\nAnswer: {final_ans}")
                elif q_txt:
                    extracted_parts.append(f"{q_id}. {q_txt}{marks_tag}")
                elif final_ans:
                    extracted_parts.append(f"{q_id}{marks_tag}: {final_ans}")
                else:
                    extracted_parts.append(' '.join(filter(None, cells)))
            else:
                extracted_parts.append(', '.join(filter(None, cells)))

        combined_text = '\n\n'.join(extracted_parts).strip()
        word_count = len(combined_text.split())

        return {
            'success': True if combined_text else False,
            'text': combined_text,
            'confidence': 100.0,
            'word_count': word_count,
            'page_count': 1,
            'segments': parse_qa_segments(combined_text),
            'engine': 'Excel / Spreadsheet Engine (openpyxl/csv)'
        }
    except Exception as e:
        return {'success': False, 'text': '', 'confidence': 0.0, 'error': f'Failed to parse spreadsheet: {str(e)}'}


def extract_text_from_omr(file_path: str) -> dict:
    """
    Parse OMR (Optical Mark Recognition) response files / answer key listings.
    Supports .omr files, CSV/text bubble response listings (e.g. 1: A, 2: C, 3: B, 4: D).
    """
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read().strip()
            
        omr_items = []
        lines = content.split('\n')
        for line in lines:
            line = line.strip()
            if not line:
                continue
            m = re.findall(r'(?:q(?:uestion)?\s*)?(\d+)\s*[\.:,\-=\)]\s*\(?([a-dA-D1-5]|true|false)\)?', line, re.IGNORECASE)
            if m:
                for q_num, choice in m:
                    omr_items.append(f"Q{q_num}: Option {choice.upper()}")
            else:
                omr_items.append(line)
                
        combined_text = '\n'.join(omr_items).strip()
        if not combined_text:
            combined_text = content
            
        return {
            'success': True if combined_text else False,
            'text': combined_text,
            'confidence': 100.0,
            'word_count': len(combined_text.split()),
            'page_count': 1,
            'segments': parse_qa_segments(combined_text),
            'engine': 'OMR Evaluation Engine'
        }
    except Exception as e:
        return {'success': False, 'text': '', 'confidence': 0.0, 'error': f'Failed to parse OMR file: {str(e)}'}


def extract_text_from_txt(file_path: str) -> dict:
    """
    Ultra-fast extraction of plain text files (.txt, .text, .md, .rtf, .json, .log).
    """
    for enc in ('utf-8', 'utf-8-sig', 'utf-16', 'latin-1', 'cp1252'):
        try:
            with open(file_path, 'r', encoding=enc) as f:
                content = f.read().strip()
                if content:
                    return {
                        'success': True,
                        'text': content,
                        'confidence': 100.0,
                        'word_count': len(content.split()),
                        'page_count': max(1, len(content.split('\n')) // 30),
                        'segments': parse_qa_segments(content),
                        'engine': f'Plain Text Parser ({enc})'
                    }
        except Exception:
            continue

    return {'success': False, 'text': '', 'confidence': 0.0, 'error': 'Could not read text file encoding.'}


def extract_text_from_file(file_path: str, include_previews: bool = False, max_previews: int = 8) -> dict:
    """
    Unified entrypoint for processing any document format:
      - Plain Text Files (.txt, .text, .md, .rtf, .json, .log)
      - Word Documents (.docx, .doc)
      - Excel Spreadsheets & CSVs (.xlsx, .xls, .csv)
      - OMR Answer Sheets & Data (.omr)
      - PDF Documents (.pdf)
      - Scanned Images & Photos (.png, .jpg, .jpeg, .bmp, .tiff, .webp)
    """
    ext = os.path.splitext(file_path)[1].lower()

    if ext in ('.txt', '.text', '.md', '.rtf', '.json', '.log'):
        return extract_text_from_txt(file_path)
    elif ext in ('.docx', '.doc'):
        return extract_text_from_docx(file_path)
    elif ext in ('.xlsx', '.xls', '.csv'):
        return extract_text_from_excel(file_path)
    elif ext == '.omr':
        return extract_text_from_omr(file_path)
    elif ext == '.pdf':
        return extract_text_from_pdf(file_path, include_previews=include_previews, max_previews=max_previews)
    else:
        return extract_text_from_image(file_path)



def extract_text_from_image(image_path: str) -> dict:
    """
    Extract text from a handwritten image file with CV enhancement and adaptive engine selection.
    """
    try:
        enhanced_pil = preprocess_image_advanced(image_path)
    except Exception:
        enhanced_pil = Image.open(image_path)

    res = _choose_best_ocr(enhanced_pil)
    if res.get('success') and res.get('text', '').strip():
        res['segments'] = parse_qa_segments(res['text'])
        return res

    return {
        'success': False,
        'text': '',
        'confidence': 0.0,
        'segments': [],
        'error': res.get('error', 'No OCR engine could extract text. Please ensure Tesseract OCR or EasyOCR is available.')
    }


def extract_text_from_pdf(pdf_path: str, include_previews: bool = False, max_previews: int = 8) -> dict:
    """
    Extract text across all pages of a PDF document.
    Uses direct embedded text extraction for digital/typed PDFs (e.g. Answer Keys)
    and parallel OpenCV + OCR for scanned handwritten booklets. When include_previews=True,
    generates upright page JPEG thumbnails in the same single pass.
    """
    # 1. Check for embedded selectable text first (instant & 100% accurate for digital PDFs)
    try:
        import pymupdf
        doc = pymupdf.open(pdf_path)
        try:
            page_count = len(doc)
            native_pages = []
            total_native_words = 0
            for i, page in enumerate(doc):
                ptxt = (page.get_text() or "").strip()
                # Ignore scanner watermark-only layers
                cleaned = re.sub(r'scanned\s+by\s+camera\s+scanner', '', ptxt, flags=re.IGNORECASE).strip()
                if len(cleaned.split()) >= 12:
                    native_pages.append(f"--- Page {i+1} ---\n{cleaned}")
                    total_native_words += len(cleaned.split())
        finally:
            doc.close()
        if native_pages and total_native_words >= 25:
            combined_native = '\n\n'.join(native_pages).strip()
            out = {
                'success': True,
                'text': combined_native,
                'confidence': 100.0,
                'word_count': total_native_words,
                'page_count': page_count,
                'segments': parse_qa_segments(combined_native),
                'engine': 'Digital PDF Text Extractor'
            }
            if include_previews:
                out['page_images'] = extract_booklet_page_previews(pdf_path, max_pages=max_previews)
            return out
    except Exception:
        pass

    # 2. Scanned PDF -> Render pages and run parallel CV + OCR (+ optional single-pass previews)
    pages = convert_pdf_to_images(pdf_path)
    if not pages:
        return {
            'success': False,
            'text': '',
            'confidence': 0.0,
            'page_count': 0,
            'error': 'Could not render pages from the PDF. Make sure pypdfium2 is installed.'
        }

    import base64
    from .cv_enhancer import enhance_and_preview_image

    def _process_page(idx_img):
        i, page_img = idx_img
        preview_entry = None
        if include_previews and i < max_previews:
            try:
                enhanced, prev_pil = enhance_and_preview_image(page_img, preview_max_dim=950)
                buf = io.BytesIO()
                prev_pil.save(buf, format='JPEG', quality=74)
                b64 = base64.b64encode(buf.getvalue()).decode('utf-8')
                preview_entry = {'page': i + 1, 'image': f"data:image/jpeg;base64,{b64}"}
            except Exception:
                enhanced = preprocess_image_advanced(page_img)
        else:
            enhanced = preprocess_image_advanced(page_img)
        res = _choose_best_ocr(enhanced)
        return i, res, preview_entry

    if len(pages) > 1:
        max_workers = min(4, len(pages), max(2, (os.cpu_count() or 4)))
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
            page_results = list(pool.map(_process_page, enumerate(pages)))
        page_results.sort(key=lambda x: x[0])
    else:
        page_results = [_process_page((0, pages[0]))]

    all_page_texts = []
    total_conf = []
    total_words = 0
    page_images = []

    for i, res, preview_entry in page_results:
        if preview_entry is not None:
            page_images.append(preview_entry)
        if res and res.get('success') and res.get('text', '').strip():
            cleaned_page_txt = re.sub(r'scanned\s+by\s+.*?camera\s+scanner', '', res['text'], flags=re.IGNORECASE).strip()
            all_page_texts.append(f"--- Page {i+1} ---\n{cleaned_page_txt}")
            total_conf.append(res['confidence'])
            total_words += res['word_count']

    combined_text = '\n\n'.join(all_page_texts).strip()
    avg_conf = round(sum(total_conf) / len(total_conf), 1) if total_conf else 0.0

    out = {
        'success': True if combined_text else False,
        'text': combined_text,
        'confidence': avg_conf,
        'word_count': total_words,
        'page_count': len(pages),
        'segments': parse_qa_segments(combined_text),
        'engine': 'Multi-Page OCR Engine'
    }
    if include_previews:
        out['page_images'] = page_images
    return out


def get_ocr_status() -> dict:
    tess = is_tesseract_available()
    easy = is_easyocr_available()
    if tess:
        primary = 'Tesseract OCR (v5+)'
    elif easy:
        primary = 'EasyOCR (Deep Learning)'
    else:
        primary = 'None'
    return {
        'tesseract': tess,
        'easyocr': easy,
        'any_available': tess or easy,
        'primary_engine': primary,
        'cv_enhancer': True
    }
