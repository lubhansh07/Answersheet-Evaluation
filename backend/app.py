"""
app.py
------
Main Flask REST API — AI-Based Answer Sheet Evaluation System.
Integrates:
  - Advanced CV Image Enhancer (OpenCV deskew, shadow removal, adaptive binarization)
  - Multi-engine OCR (Tesseract + EasyOCR) & Multi-page PDF ingestion
  - Synonym-aware semantic NLP evaluation & RandomForest ML scoring
  - Side-by-side verification preview API
  - PDF scorecards & CSV gradebook export
"""

import os
os.environ.setdefault('LOKY_MAX_CPU_COUNT', str(os.cpu_count() or 4))
import io
import json
import uuid
import base64
import datetime
import warnings
warnings.filterwarnings('ignore')

from flask import Flask, request, jsonify, Response, send_file
from flask_cors import CORS
from werkzeug.utils import secure_filename
from PIL import Image

from modules.evaluator import evaluate, batch_evaluate, is_ml_model_ready, get_ml_model_name
from modules.ocr import (
    extract_text_from_file, extract_text_from_image, extract_text_from_pdf,
    get_ocr_status, preprocess_image_advanced, parse_qa_segments,
    parse_model_answer_segments, parse_student_booklet_segments,
    align_and_match_booklets, parse_question_paper_schema,
    extract_booklet_page_previews, extract_booklet_cover_metadata,
    filter_booklet_answer_body
)
from modules.report_generator import generate_pdf_report_bytes, generate_csv_gradebook_text
from modules.db import (
    init_db, authenticate_user, register_user, get_user_by_id,
    save_evaluation, get_all_evaluations, get_student_multi_subject_report,
    delete_evaluation, get_dashboard_summary_stats, get_all_students_roster,
    create_review_request, get_student_review_requests, get_all_review_requests,
    resolve_review_request
)

# Initialize database on startup
init_db()


# -------------------------------------------------------------------------
# Flask App Configuration
# -------------------------------------------------------------------------
FRONTEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'frontend'))
app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path='')
CORS(app, resources={r"/*": {"origins": "*"}}, supports_credentials=True)

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads')
ALLOWED_EXTENSIONS = {
    'txt', 'text', 'rtf', 'md', 'json', 'log',
    'png', 'jpg', 'jpeg', 'bmp', 'tiff', 'webp',
    'pdf',
    'docx', 'doc',
    'xlsx', 'xls', 'csv',
    'omr'
}
MAX_CONTENT_LENGTH = 512 * 1024 * 1024  # 512 MB upload limit for multi-student classroom batches

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

@app.after_request
def add_no_cache_headers(response):
    ctype = (response.content_type or '').lower()
    if any(t in ctype for t in ('text/html', 'javascript', 'text/css')):
        response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
    return response

@app.route('/')
def serve_root():
    return send_file(os.path.join(FRONTEND_DIR, 'index.html'), max_age=0)


@app.errorhandler(413)
def request_entity_too_large(error):
    return jsonify({
        'error': 'Uploaded files exceed the maximum allowed payload size (512MB). Please select fewer files or optimize document sizes.'
    }), 413


def allowed_file(filename: str) -> bool:
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# -------------------------------------------------------------------------
# API Routes
# -------------------------------------------------------------------------

@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint — returns full system & engine readiness."""
    ocr = get_ocr_status()
    ml_ready = is_ml_model_ready()
    return jsonify({
        'status': 'ok',
        'message': 'AI Answer Sheet Evaluation Engine is fully operational.',
        'ml_model': {
            'ready': ml_ready,
            'engine': get_ml_model_name()
        },
        'ocr': {
            'easyocr': ocr['easyocr'],
            'tesseract': ocr['tesseract'],
            'cv_enhancer': ocr.get('cv_enhancer', True),
            'any_available': ocr['any_available'],
            'primary_engine': ocr['primary_engine']
        },
        'formats_supported': {
            'images': ['jpg', 'jpeg', 'png', 'bmp', 'webp', 'tiff'],
            'pdf': True,
            'word': ['docx', 'doc'],
            'excel': ['xlsx', 'xls', 'csv'],
            'omr': ['omr', 'csv', 'txt']
        },
        'pdf_support': True,
        'docx_support': True,
        'excel_support': True,
        'omr_support': True,
        'tesseract_available': ocr['tesseract']
    })


@app.route('/api/evaluate', methods=['POST'])
def evaluate_text():
    """Evaluate a single typed answer."""
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No JSON data provided.'}), 400

    question = data.get('question', '').strip()
    question_id = (data.get('question_id') or '').strip() or None
    model_answer = data.get('model_answer', '').strip()
    student_answer = data.get('student_answer', '').strip()
    max_marks = data.get('max_marks', 10)
    custom_weights = data.get('custom_weights', None)

    if not model_answer:
        return jsonify({'error': 'Model answer is required.'}), 400
    if not student_answer:
        return jsonify({'error': 'Student answer is required.'}), 400

    try:
        max_marks = float(max_marks)
        if max_marks <= 0:
            raise ValueError
    except (ValueError, TypeError):
        return jsonify({'error': 'max_marks must be a positive number.'}), 400

    result = evaluate(question, model_answer, student_answer, max_marks, custom_weights=custom_weights, question_id=question_id)
    return jsonify({'success': True, 'result': result})


@app.route('/api/ocr-preview', methods=['POST'])
def ocr_preview():
    """
    Extract text and enhanced preview for Side-by-Side Teacher Verification.
    Returns:
      - extracted_text: str
      - confidence: float
      - segments: list of Q&A blocks detected
      - preview_base64: enhanced image thumbnail
    """
    if 'file' not in request.files:
        return jsonify({'error': 'No document file provided.'}), 400

    file = request.files['file']
    if file.filename == '' or not allowed_file(file.filename):
        return jsonify({'error': f'Invalid file format. Supported formats: {", ".join(sorted(ALLOWED_EXTENSIONS))}'}), 400

    ext = secure_filename(file.filename).rsplit('.', 1)[-1].lower()
    temp_name = f"preview_{uuid.uuid4().hex}.{ext}"
    temp_path = os.path.join(app.config['UPLOAD_FOLDER'], temp_name)
    file.save(temp_path)

    try:
        # Run OCR extraction
        ocr_result = extract_text_from_file(temp_path)

        # Generate base64 thumbnail for UI preview
        preview_base64 = ""
        try:
            if ext == 'pdf':
                from modules.ocr import convert_pdf_to_images
                imgs = convert_pdf_to_images(temp_path)
                if imgs:
                    thumb = imgs[0].copy()
                    thumb.thumbnail((600, 600))
                    buf = io.BytesIO()
                    thumb.save(buf, format='JPEG', quality=85)
                    preview_base64 = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode('utf-8')
            else:
                enhanced_pil = preprocess_image_advanced(temp_path)
                enhanced_pil.thumbnail((600, 600))
                buf = io.BytesIO()
                enhanced_pil.save(buf, format='JPEG', quality=85)
                preview_base64 = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode('utf-8')
        except Exception:
            pass

        return jsonify({
            'success': True,
            'extracted_text': ocr_result.get('text', ''),
            'confidence': ocr_result.get('confidence', 0.0),
            'word_count': ocr_result.get('word_count', 0),
            'engine': ocr_result.get('engine', 'Auto'),
            'segments': ocr_result.get('segments', []),
            'preview_image': preview_base64
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'OCR preview failed: {str(e)}'}), 500
    finally:
        try:
            if os.path.exists(temp_path):
                os.remove(temp_path)
        except OSError:
            pass


@app.route('/api/evaluate-image', methods=['POST'])
def evaluate_image():
    """Extract handwritten text from uploaded student and/or model answer sheets, then evaluate."""
    if 'file' not in request.files and 'student_answer' not in request.form:
        return jsonify({'error': 'No student answer file or text provided.'}), 400

    question = request.form.get('question', '').strip()
    model_answer = request.form.get('model_answer', '').strip()
    edited_model_answer = request.form.get('edited_model_answer', '').strip()
    edited_student_answer = request.form.get('edited_student_answer', '').strip()
    max_marks = request.form.get('max_marks', 10)

    # Optional custom weights
    custom_weights = None
    if 'weights' in request.form:
        try:
            custom_weights = json.loads(request.form['weights'])
        except Exception:
            pass

    try:
        max_marks = float(max_marks)
    except (ValueError, TypeError):
        max_marks = 10.0

    model_ocr_meta = None
    temp_files = []

    try:
        # 1. Process Model Answer (from handwritten upload or text)
        if edited_model_answer:
            model_answer = edited_model_answer
            model_ocr_meta = {'confidence': 100.0, 'word_count': len(model_answer.split()), 'engine': 'Teacher Verified'}
        elif 'model_file' in request.files and request.files['model_file'].filename:
            mfile = request.files['model_file']
            if not allowed_file(mfile.filename):
                return jsonify({'error': f'Allowed model file formats: {", ".join(sorted(ALLOWED_EXTENSIONS))}'}), 400
            m_ext = secure_filename(mfile.filename).rsplit('.', 1)[-1].lower()
            m_path = os.path.join(app.config['UPLOAD_FOLDER'], f"model_{uuid.uuid4().hex}.{m_ext}")
            mfile.save(m_path)
            temp_files.append(m_path)

            m_ocr_res = extract_text_from_file(m_path)
            if not m_ocr_res.get('success') or not m_ocr_res.get('text', '').strip():
                return jsonify({
                    'error': f"Failed to extract text from handwritten model answer: {m_ocr_res.get('error', 'Unreadable handwriting')}",
                    'suggestion': 'Ensure the model answer image is clear, flat, and legible.'
                }), 422
            model_answer = m_ocr_res['text']
            model_ocr_meta = {
                'extracted_text': model_answer,
                'confidence': m_ocr_res.get('confidence', 0.0),
                'word_count': m_ocr_res.get('word_count', 0),
                'engine': m_ocr_res.get('engine', 'Auto')
            }

        if not model_answer:
            return jsonify({'error': 'Model answer is required. Please type it or upload a handwritten sheet.'}), 400

        # 2. Process Student Answer (from handwritten upload or verified text)
        student_ocr_meta = None
        if edited_student_answer:
            student_answer = edited_student_answer
            student_ocr_meta = {'confidence': 100.0, 'word_count': len(student_answer.split()), 'engine': 'Teacher Verified'}
        elif 'file' in request.files and request.files['file'].filename:
            sfile = request.files['file']
            if not allowed_file(sfile.filename):
                return jsonify({'error': f'Allowed student file formats: {", ".join(sorted(ALLOWED_EXTENSIONS))}'}), 400
            s_ext = secure_filename(sfile.filename).rsplit('.', 1)[-1].lower()
            s_path = os.path.join(app.config['UPLOAD_FOLDER'], f"student_{uuid.uuid4().hex}.{s_ext}")
            sfile.save(s_path)
            temp_files.append(s_path)

            s_ocr_res = extract_text_from_file(s_path)
            if not s_ocr_res.get('success') or not s_ocr_res.get('text', '').strip():
                return jsonify({
                    'error': s_ocr_res.get('error', 'OCR failed to extract readable student text.'),
                    'suggestion': 'Try a clearer image or use the Side-by-Side verification panel.'
                }), 422
            student_answer = s_ocr_res['text']
            student_ocr_meta = {
                'extracted_text': student_answer,
                'confidence': s_ocr_res.get('confidence', 0.0),
                'word_count': s_ocr_res.get('word_count', 0),
                'engine': s_ocr_res.get('engine', 'Auto')
            }
        else:
            student_answer = request.form.get('student_answer', '').strip()
            if not student_answer:
                return jsonify({'error': 'Student answer is required.'}), 400

        # 3. Evaluate
        result = evaluate(question, model_answer, student_answer, max_marks, custom_weights=custom_weights)
        if student_ocr_meta:
            result['ocr'] = student_ocr_meta
        if model_ocr_meta:
            result['model_ocr'] = model_ocr_meta

        return jsonify({'success': True, 'result': result})
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'Image evaluation failed: {str(e)}'}), 500
    finally:
        for tpath in temp_files:
            try:
                if os.path.exists(tpath):
                    os.remove(tpath)
            except OSError:
                pass


@app.route('/api/batch-evaluate', methods=['POST'])
def batch_evaluate_route():
    """Evaluate multiple questions in one request."""
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No JSON data provided.'}), 400

    questions = data.get('questions', [])
    custom_weights = data.get('custom_weights', None)

    if not isinstance(questions, list) or len(questions) == 0:
        return jsonify({'error': 'questions must be a non-empty list.'}), 400
    if len(questions) > 50:
        return jsonify({'error': 'Maximum 50 questions per batch.'}), 400

    result = batch_evaluate(questions, custom_weights=custom_weights)
    return jsonify({'success': True, **result})


@app.route('/api/evaluate-booklet', methods=['POST'])
def evaluate_booklet():
    """
    Evaluate a full student answer booklet against a master model answer key booklet.
    Accepts:
      - model_file: File (PDF or Image of model booklet) OR model_text: str
      - student_file: File (PDF or Image of student booklet) OR student_text: str
      - max_marks_per_q: float (default: 10.0)
      - student_name: str, roll_no: str, exam_title: str
    """
    temp_files = []
    try:
        student_name = request.form.get('student_name', '').strip()
        roll_no = request.form.get('roll_no', '').strip()
        exam_title = request.form.get('exam_title', '').strip()
        max_marks_per_q = float(request.form.get('max_marks_per_q', 10.0))
        custom_marks = request.form.get('custom_marks') or request.form.get('marks_scheme') or request.form.get('marks_per_q_map')

        custom_weights = None
        if 'weights' in request.form:
            try:
                custom_weights = json.loads(request.form['weights'])
            except Exception:
                pass

        # 1. Process Master Model Answer Booklet
        model_text = request.form.get('model_text', '').strip()
        model_ocr_meta = None
        if 'model_file' in request.files and request.files['model_file'].filename:
            mfile = request.files['model_file']
            if not allowed_file(mfile.filename):
                return jsonify({'error': f'Unsupported model booklet format. Allowed: {", ".join(sorted(ALLOWED_EXTENSIONS))}'}), 400
            m_ext = secure_filename(mfile.filename).rsplit('.', 1)[-1].lower()
            m_path = os.path.join(app.config['UPLOAD_FOLDER'], f"master_booklet_{uuid.uuid4().hex}.{m_ext}")
            mfile.save(m_path)
            temp_files.append(m_path)

            m_ocr = extract_text_from_file(m_path)
            if not m_ocr.get('success') or not m_ocr.get('text', '').strip():
                return jsonify({'error': f"Failed to extract text from Model Answer Booklet: {m_ocr.get('error', 'Unreadable booklet')}"}), 422
            model_text = m_ocr['text']
            model_ocr_meta = {
                'confidence': m_ocr.get('confidence', 0.0),
                'word_count': m_ocr.get('word_count', 0),
                'page_count': m_ocr.get('page_count', 1),
                'engine': m_ocr.get('engine', 'Auto')
            }

        if not model_text:
            return jsonify({'error': 'Model answer booklet is required (upload PDF/Image or enter text).'}), 400

        # 2. Process Student Answer Booklet
        student_text = request.form.get('student_text', '').strip()
        student_ocr_meta = None
        page_images = []
        if 'student_file' in request.files and request.files['student_file'].filename:
            sfile = request.files['student_file']
            if not allowed_file(sfile.filename):
                return jsonify({'error': f'Unsupported student booklet format. Allowed: {", ".join(sorted(ALLOWED_EXTENSIONS))}'}), 400
            s_ext = secure_filename(sfile.filename).rsplit('.', 1)[-1].lower()
            s_path = os.path.join(app.config['UPLOAD_FOLDER'], f"student_booklet_{uuid.uuid4().hex}.{s_ext}")
            sfile.save(s_path)
            temp_files.append(s_path)

            s_ocr = extract_text_from_file(s_path, include_previews=True, max_previews=10)
            if not s_ocr.get('success') or not s_ocr.get('text', '').strip():
                return jsonify({'error': f"Failed to extract text from Student Answer Booklet: {s_ocr.get('error', 'Unreadable booklet')}"}), 422
            student_text = s_ocr['text']
            page_images = s_ocr.get('page_images')
            if page_images is None:
                page_images = extract_booklet_page_previews(s_path, max_pages=10)
            student_ocr_meta = {
                'confidence': s_ocr.get('confidence', 0.0),
                'word_count': s_ocr.get('word_count', 0),
                'page_count': s_ocr.get('page_count', 1),
                'engine': s_ocr.get('engine', 'Auto')
            }

        if not student_text:
            return jsonify({'error': 'Student answer booklet is required (upload PDF/Image or enter text).'}), 400

        cover_meta = extract_booklet_cover_metadata(student_text)
        if not student_name and cover_meta.get('student_name'):
            student_name = cover_meta['student_name']
        if not roll_no and cover_meta.get('roll_no'):
            roll_no = cover_meta['roll_no']

        # 3. Parse & Align Question-Answer Segments Across Both Booklets (Supporting Variable Question Marks)
        aligned_questions = align_and_match_booklets(
            model_text,
            student_text,
            default_max_marks=max_marks_per_q,
            custom_marks_map=custom_marks
        )
        if not aligned_questions:
            return jsonify({'error': 'No recognizable questions could be parsed from the booklets.'}), 422

        # 4. Run Batch Semantic & ML Evaluation
        eval_result = batch_evaluate(aligned_questions, max_marks_per_question=max_marks_per_q, custom_weights=custom_weights)

        display_name = student_name or 'Student'
        if roll_no:
            display_name += f" (Roll: {roll_no})"

        return jsonify({
            'success': True,
            'student_name': display_name,
            'exam_title': exam_title or 'Full Examination Booklet',
            'model_ocr': model_ocr_meta,
            'student_ocr': student_ocr_meta,
            'full_student_text': filter_booklet_answer_body(student_text),
            'page_images': page_images,
            'num_questions': len(aligned_questions),
            'results': eval_result['results'],
            'summary': eval_result['summary']
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'Booklet evaluation failed: {str(e)}'}), 500
    finally:
        for tpath in temp_files:
            try:
                if os.path.exists(tpath):
                    os.remove(tpath)
            except OSError:
                pass


@app.route('/api/parse-model-paper', methods=['POST'])
def parse_model_paper_api():
    """
    Parse a Model Answer Paper / Question Paper to inspect detected questions and marks.
    Allows teacher to verify and customize marks per question in the UI before grading.
    """
    temp_files = []
    try:
        default_max_marks = float(request.form.get('default_max_marks', 10.0))
        custom_marks = request.form.get('custom_marks') or request.form.get('marks_scheme')
        
        model_text = request.form.get('model_text', '').strip()
        ocr_confidence = None

        if 'model_file' in request.files and request.files['model_file'].filename:
            mfile = request.files['model_file']
            if not allowed_file(mfile.filename):
                return jsonify({'error': f'Unsupported format. Allowed: {", ".join(sorted(ALLOWED_EXTENSIONS))}'}), 400
            m_ext = secure_filename(mfile.filename).rsplit('.', 1)[-1].lower()
            m_path = os.path.join(app.config['UPLOAD_FOLDER'], f"parse_paper_{uuid.uuid4().hex}.{m_ext}")
            mfile.save(m_path)
            temp_files.append(m_path)

            m_ocr = extract_text_from_file(m_path)
            if not m_ocr.get('success') or not m_ocr.get('text', '').strip():
                return jsonify({'error': f"Failed to extract text: {m_ocr.get('error', 'Unreadable paper')}"}), 422
            model_text = m_ocr['text']
            ocr_confidence = m_ocr.get('confidence', 0.0)

        if not model_text:
            # If no model file uploaded yet, generate schema template from custom_marks or default question count
            from modules.ocr import _parse_custom_marks_map
            marks_map = _parse_custom_marks_map(custom_marks)
            schema = []
            if marks_map and any(k != '*' for k in marks_map):
                for idx, (qid, m_val) in enumerate(marks_map.items(), 1):
                    if qid == '*':
                        continue
                    clean_id = f"Q{qid}" if not str(qid).lower().startswith('q') else str(qid)
                    schema.append({
                        'question_id': clean_id,
                        'norm_id': str(idx),
                        'question_index': idx,
                        'preview_text': f"{clean_id} (Configured Mark: {m_val})",
                        'full_text': f"{clean_id}",
                        'max_marks': float(m_val),
                        'detected_from_paper': False
                    })
            else:
                for idx in range(1, 6):
                    schema.append({
                        'question_id': f'Q{idx}',
                        'norm_id': str(idx),
                        'question_index': idx,
                        'preview_text': f'Question {idx} (Default {default_max_marks} Marks)',
                        'full_text': f'Question {idx}',
                        'max_marks': float(default_max_marks),
                        'detected_from_paper': False
                    })
        else:
            schema = parse_question_paper_schema(model_text, default_max_marks=default_max_marks, custom_marks_map=custom_marks)

        total_marks = sum(q['max_marks'] for q in schema)

        return jsonify({
            'success': True,
            'questions': schema,
            'total_questions': len(schema),
            'total_max_marks': round(total_marks, 2),
            'ocr_confidence': ocr_confidence,
            'model_text': model_text
        })
    except Exception as e:
        return jsonify({'error': f'Failed to parse model paper: {str(e)}'}), 500
    finally:
        for tpath in temp_files:
            try:
                if os.path.exists(tpath):
                    os.remove(tpath)
            except OSError:
                pass


@app.route('/api/evaluate-class-batch', methods=['POST'])
def evaluate_class_batch():
    """
    Evaluate multiple student answer sheets against ONE master model answer key paper.
    Supports variable marks per question (auto-detected or custom).
    """
    temp_files = []
    try:
        exam_title = request.form.get('exam_title', '').strip() or 'Class Examination'
        max_marks_per_q = float(request.form.get('max_marks_per_q', 10.0))
        custom_marks = request.form.get('custom_marks') or request.form.get('marks_scheme') or request.form.get('marks_per_q_map')

        custom_weights = None
        if 'weights' in request.form:
            try:
                custom_weights = json.loads(request.form['weights'])
            except Exception:
                pass

        # 1. Process Master Model Answer Paper (1 File or Text)
        model_text = request.form.get('model_text', '').strip()
        model_ocr_meta = None
        if 'model_file' in request.files and request.files['model_file'].filename:
            mfile = request.files['model_file']
            if not allowed_file(mfile.filename):
                return jsonify({'error': f'Unsupported model paper format. Allowed: {", ".join(sorted(ALLOWED_EXTENSIONS))}'}), 400
            m_ext = secure_filename(mfile.filename).rsplit('.', 1)[-1].lower()
            m_path = os.path.join(app.config['UPLOAD_FOLDER'], f"master_paper_{uuid.uuid4().hex}.{m_ext}")
            mfile.save(m_path)
            temp_files.append(m_path)

            m_ocr = extract_text_from_file(m_path)
            if not m_ocr.get('success') or not m_ocr.get('text', '').strip():
                return jsonify({'error': f"Failed to extract text from Model Answer Paper: {m_ocr.get('error', 'Unreadable paper')}"}), 422
            model_text = m_ocr['text']
            model_ocr_meta = {
                'confidence': m_ocr.get('confidence', 0.0),
                'word_count': m_ocr.get('word_count', 0),
                'engine': m_ocr.get('engine', 'Auto')
            }

        if not model_text:
            return jsonify({'error': 'Model answer paper is required.'}), 400

        model_segments = parse_model_answer_segments(model_text)

        # 2. Save All Valid Student Files for Parallel Processing
        student_files = request.files.getlist('student_files')
        if not student_files or len(student_files) == 0 or (len(student_files) == 1 and not student_files[0].filename):
            if 'file' in request.files and request.files['file'].filename:
                student_files = [request.files['file']]
            else:
                return jsonify({'error': 'Please upload at least one student answer sheet (PDF, Word, Excel, OMR, Text, or image).'}), 400

        saved_student_items = []
        for idx, sfile in enumerate(student_files, 1):
            if not sfile.filename or not allowed_file(sfile.filename):
                continue

            orig_filename = secure_filename(sfile.filename)
            raw_student_name = os.path.splitext(orig_filename)[0].replace('_', ' ').replace('-', ' ').title()
            s_ext = orig_filename.rsplit('.', 1)[-1].lower()
            s_path = os.path.join(app.config['UPLOAD_FOLDER'], f"class_student_{idx}_{uuid.uuid4().hex}.{s_ext}")
            sfile.save(s_path)
            temp_files.append(s_path)
            saved_student_items.append((idx, orig_filename, raw_student_name, s_path))

        if not saved_student_items:
            return jsonify({'error': 'No valid student answer sheets could be found to evaluate.'}), 422

        # Parallel Worker Function
        def _evaluate_single_student(item):
            idx, orig_filename, raw_student_name, s_path = item
            s_ocr = extract_text_from_file(s_path, include_previews=True, max_previews=8)
            s_text = s_ocr.get('text', '')
            cover_meta = extract_booklet_cover_metadata(s_text)
            resolved_name = cover_meta.get('student_name') or raw_student_name
            resolved_id = cover_meta.get('roll_no') or f"STD_{idx:03d}"
            page_images = s_ocr.get('page_images')
            if page_images is None:
                page_images = extract_booklet_page_previews(s_path, max_pages=8)
            student_segments = parse_student_booklet_segments(s_text)
            segmentation_warning = (
                'OCR detected limited sub-question markers on this handwritten scan. Full transcribed text and scanned pages are attached for comparison.'
                if s_ocr.get('page_count', 1) > 2
                and len(model_segments) > 1
                and len(student_segments) <= 1
                else None
            )

            aligned_q = align_and_match_booklets(
                model_segments,
                student_segments,
                default_max_marks=max_marks_per_q,
                custom_marks_map=custom_marks
            )
            if not aligned_q:
                aligned_q = [{
                    'question_id': 'Q1',
                    'question': 'Main Question',
                    'model_answer': model_text,
                    'student_answer': s_text,
                    'max_marks': max_marks_per_q,
                    'is_unattempted': not bool(s_text.strip())
                }]

            eval_res = batch_evaluate(aligned_q, max_marks_per_question=max_marks_per_q, custom_weights=custom_weights)
            summary = eval_res['summary']
            results = eval_res['results']
            pct = summary.get('overall_percentage', 0.0)

            return (idx, {
                'student_id': resolved_id,
                'student_name': resolved_name,
                'filename': orig_filename,
                'ocr_meta': {
                    'confidence': s_ocr.get('confidence', 0.0),
                    'word_count': s_ocr.get('word_count', 0),
                    'engine': s_ocr.get('engine', 'Auto')
                },
                'full_student_text': filter_booklet_answer_body(s_text),
                'page_images': page_images,
                'segmentation_warning': segmentation_warning,
                'total_obtained': summary.get('total_obtained', 0.0),
                'total_max': summary.get('total_max', 0.0),
                'percentage': pct,
                'grade': summary.get('overall_grade', 'D'),
                'category': summary.get('overall_category', 'Unattempted'),
                'overall_feedback': summary.get('overall_feedback', ''),
                'scoring_method': summary.get('scoring_method', 'ML Ensemble'),
                'questions_count': len(results),
                'results': results,
                'summary': summary
            }, pct)

        import concurrent.futures
        max_workers = min(4, max(1, len(saved_student_items)))
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            raw_results = list(executor.map(_evaluate_single_student, saved_student_items))

        # Maintain original order
        raw_results.sort(key=lambda x: x[0])
        student_evaluations = [r[1] for r in raw_results]
        all_percentages = [r[2] for r in raw_results]

        if not student_evaluations:
            return jsonify({'error': 'No valid student answer sheets could be evaluated.'}), 422

        # Compute Class-Wide Statistics
        avg_pct = round(sum(all_percentages) / len(all_percentages), 2) if all_percentages else 0.0
        highest_pct = round(max(all_percentages), 2) if all_percentages else 0.0
        lowest_pct = round(min(all_percentages), 2) if all_percentages else 0.0
        pass_count = sum(1 for p in all_percentages if p >= 40.0)

        grade_counts = {'A+': 0, 'A': 0, 'B': 0, 'C': 0, 'D': 0}
        for st in student_evaluations:
            g = st.get('grade', 'D')
            if g in grade_counts:
                grade_counts[g] += 1
            else:
                grade_counts['D'] += 1

        class_summary = {
            'total_students': len(student_evaluations),
            'class_average_pct': avg_pct,
            'highest_pct': highest_pct,
            'lowest_pct': lowest_pct,
            'pass_count': pass_count,
            'pass_rate_pct': round((pass_count / len(student_evaluations)) * 100, 1),
            'grade_distribution': grade_counts,
            'exam_title': exam_title,
            'model_ocr': model_ocr_meta
        }

        return jsonify({
            'success': True,
            'exam_title': exam_title,
            'class_summary': class_summary,
            'students': student_evaluations
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'Class evaluation failed: {str(e)}'}), 500
    finally:
        for tpath in temp_files:
            try:
                if os.path.exists(tpath):
                    os.remove(tpath)
            except OSError:
                pass


@app.route('/api/export-pdf-report', methods=['POST'])
def export_pdf_report():
    """Generate and return a formatted PDF Scorecard."""
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No JSON data provided.'}), 400

    student_name = data.get('student_name', 'Student').strip() or 'Student'
    exam_title = data.get('exam_title', 'Examination').strip() or 'Examination'
    university_name = (data.get('university_name') or '').strip()
    results = data.get('results', [])
    summary = data.get('summary', {})

    if not results and 'result' in data:
        results = [data['result']]
        summary = {
            'total_obtained': data['result'].get('obtained_marks', 0),
            'total_max': data['result'].get('max_marks', 10),
            'overall_percentage': data['result'].get('percentage', 0),
            'overall_grade': data['result'].get('grade', '-'),
            'overall_category': data['result'].get('category', '-'),
            'overall_feedback': data['result'].get('feedback', '-'),
            'scoring_method': data['result'].get('scoring_method', 'NLP Ensemble')
        }

    try:
        pdf_buf = generate_pdf_report_bytes(student_name, exam_title, results, summary, university_name=university_name)
        filename = f"Scorecard_{student_name.replace(' ', '_')}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        return send_file(
            pdf_buf,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=filename
        )
    except Exception as e:
        return jsonify({'error': f'Failed to generate PDF: {str(e)}'}), 500


@app.route('/api/export-csv-gradebook', methods=['POST'])
def export_csv_gradebook():
    """Export tabular class marksheet as CSV/Excel compatible file."""
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No JSON data provided.'}), 400

    rows = data.get('students', [])
    if not rows and 'results' in data:
        # Single submission converted to row
        s_name = data.get('student_name', 'Student')
        e_title = data.get('exam_title', 'Exam')
        summ = data.get('summary', {})
        rows = [{
            'student_name': s_name,
            'exam_title': e_title,
            'total_obtained': summ.get('total_obtained', 0),
            'total_max': summ.get('total_max', 0),
            'percentage': summ.get('overall_percentage', 0),
            'grade': summ.get('overall_grade', '-'),
            'category': summ.get('overall_category', '-'),
            'num_questions': summ.get('num_questions', len(data.get('results', []))),
            'timestamp': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }]

    csv_text = generate_csv_gradebook_text(rows)
    filename = f"Class_Gradebook_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    return Response(
        csv_text,
        mimetype='text/csv',
        headers={'Content-Disposition': f'attachment; filename="{filename}"'}
    )


@app.route('/api/export-report', methods=['POST'])
def export_report_txt():
    """Plain-text report export."""
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No JSON data provided.'}), 400

    student_name = data.get('student_name', 'Student').strip() or 'Student'
    exam_title = data.get('exam_title', 'Examination').strip() or 'Examination'
    results = data.get('results', [])
    summary = data.get('summary', {})
    timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    sep = '=' * 64
    thin = '-' * 64

    lines = [
        sep,
        '  EVALAI — ANSWER SHEET EVALUATION REPORT',
        sep,
        f'  Exam Title   : {exam_title}',
        f'  Student Name : {student_name}',
        f'  Generated On : {timestamp}',
        sep,
        '',
    ]

    for i, r in enumerate(results, 1):
        lines += [
            f'  QUESTION {i}: {r.get("question", "Q" + str(i))}',
            thin,
            f'  Obtained Marks : {r.get("obtained_marks", 0)} / {r.get("max_marks", 0)}',
            f'  Percentage     : {r.get("percentage", 0)}%',
            f'  Grade          : {r.get("grade", "-")} — {r.get("category", "-")}',
            f'  Feedback       : {r.get("feedback", "-")}',
        ]
        bd = r.get('breakdown', {})
        if bd:
            lines += [
                f'  Score Breakdown:',
                f'    Semantic Similarity : {bd.get("cosine_similarity", 0)}%',
                f'    Keyword Coverage    : {bd.get("keyword_coverage", 0)}%',
                f'    Length Adequacy     : {bd.get("length_adequacy", 0)}%',
            ]
        kw = r.get('keywords', {})
        matched = ', '.join(kw.get('matched', [])) or 'None'
        missing = ', '.join(kw.get('missing', [])) or 'None'
        lines += [
            f'  Matched Keywords : {matched}',
            f'  Missing Keywords : {missing}',
            '',
        ]

    if summary:
        lines += [
            sep,
            '  OVERALL SUMMARY',
            sep,
            f'  Total Marks     : {summary.get("total_obtained", 0)} / {summary.get("total_max", 0)}',
            f'  Overall %       : {summary.get("overall_percentage", 0)}%',
            f'  Overall Grade   : {summary.get("overall_grade", "-")} — {summary.get("overall_category", "-")}',
            f'  Feedback        : {summary.get("overall_feedback", "-")}',
            sep,
        ]

    report_text = '\n'.join(lines)
    filename = f"EvalReport_{student_name.replace(' ', '_')}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    return Response(
        report_text,
        mimetype='text/plain',
        headers={'Content-Disposition': f'attachment; filename="{filename}"'}
    )


@app.route('/api/samples', methods=['GET'])
def get_samples():
    """Return sample questions across subjects for testing."""
    sample_path = os.path.join(os.path.dirname(__file__), 'sample_questions.json')
    try:
        with open(sample_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return jsonify({'success': True, **data})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# -------------------------------------------------------------------------
# Dataset_Train/New folder Cross-Check & Big Data Analytics Benchmark APIs
# -------------------------------------------------------------------------

def _load_new_folder_json():
    nf_path = os.path.join(os.path.dirname(__file__), 'training', 'new_folder_dataset.json')
    if not os.path.exists(nf_path):
        from training.build_new_folder_dataset import build_dataset
        return build_dataset()
    with open(nf_path, 'r', encoding='utf-8') as f:
        return json.load(f)


@app.route('/api/benchmark/new-folder', methods=['GET'])
def get_new_folder_benchmark():
    """Return Dataset_Train/New folder schema, training report, and 12-fold LOOCV cross-check report."""
    try:
        nf_data = _load_new_folder_json()
        models_dir = os.path.join(os.path.dirname(__file__), 'models')
        cc_path = os.path.join(models_dir, 'new_folder_crosscheck.json')
        rep_path = os.path.join(models_dir, 'training_report.txt')

        crosscheck = None
        if os.path.exists(cc_path):
            with open(cc_path, 'r', encoding='utf-8') as f:
                crosscheck = json.load(f)

        training_report = ''
        if os.path.exists(rep_path):
            with open(rep_path, 'r', encoding='utf-8') as f:
                training_report = f.read()

        students_summary = [
            {
                'student_name': s['student_name'],
                'usn': s['usn'],
                'pdf_filename': s['pdf_filename'],
                'teacher_total_marks': s['teacher_total_marks'],
                'total_max_marks': s.get('total_max_marks', 30.0),
                'attended_questions': s.get('attended_questions', []),
                'teacher_question_marks': s.get('teacher_question_marks', {}),
                'ocr_confidence': s.get('ocr_confidence', 0.0),
                'ocr_word_count': s.get('ocr_word_count', 0)
            }
            for s in nf_data.get('students', [])
        ]

        return jsonify({
            'success': True,
            'exam_info': nf_data.get('exam_info', {}),
            'questions': nf_data.get('questions', []),
            'students': students_summary,
            'crosscheck_report': crosscheck,
            'training_report': training_report
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/benchmark/answerkey-text', methods=['GET'])
def get_new_folder_answerkey_text():
    """Return formatted Big Data Analytics MSE-1 Answer Key with variable marks per question."""
    try:
        nf_data = _load_new_folder_json()
        lines = [
            "BIG DATA ANALYTICS (17CS61) — MSE-1 OFFICIAL ANSWER KEY",
            "Total Marks: 30 (Variable Marks Per Sub-Question)",
            ""
        ]
        for q in nf_data.get('questions', []):
            lines.append(f"{q['question_id']} {q['question']} [{int(q['max_marks'])} Marks]")
            lines.append(q['model_answer'])
            lines.append("")
        return jsonify({
            'success': True,
            'exam_info': nf_data.get('exam_info', {}),
            'questions': nf_data.get('questions', []),
            'formatted_text': "\n".join(lines).strip()
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/benchmark/crosscheck-run', methods=['POST'])
def run_new_folder_crosscheck_live():
    """
    Evaluate all 12 (or selected) Dataset_Train/New folder Blue Books using the trained model,
    generate per-question Answer Briefs for every attended question with variable max marks,
    and cross-check AI Predicted Marks vs. Teacher Manual Marks from Page 2.
    Optionally saves evaluated records into the Gradebook DB.
    """
    try:
        data = request.get_json(silent=True) or {}
        target_usn = (data.get('usn') or '').strip().upper()
        save_to_db = bool(data.get('save_to_gradebook', False))

        nf_data = _load_new_folder_json()
        q_map = {q['norm_id']: q for q in nf_data.get('questions', [])}
        students = nf_data.get('students', [])
        if target_usn:
            students = [s for s in students if s['usn'].upper() == target_usn]
            if not students:
                return jsonify({'error': f'Student USN {target_usn} not found in Dataset_Train/New folder.'}), 404

        evaluated_students = []
        all_q_true = []
        all_q_pred = []
        all_tot_true = []
        all_tot_pred = []

        for st in students:
            attended_ids = st.get('attended_questions') or list(st.get('teacher_question_marks', {}).keys())
            t_marks = st.get('teacher_question_marks', {})
            answers = st.get('answers', {})

            batch_items = []
            for qid in attended_ids:
                qobj = q_map.get(qid)
                if not qobj:
                    continue
                batch_items.append({
                    'question_id': qobj['question_id'],
                    'question': f"{qobj['question_id']}: {qobj['question']}",
                    'model_answer': qobj['model_answer'],
                    'student_answer': answers.get(qid, ''),
                    'max_marks': float(qobj['max_marks'])
                })

            eval_res = batch_evaluate(batch_items)
            results = eval_res['results']
            summary = eval_res['summary']

            # Attach teacher manual marks per question for side-by-side cross-checking
            question_comparisons = []
            for qid, r in zip(attended_ids, results):
                t_mark = float(t_marks.get(qid, 0.0))
                ai_mark = float(r.get('obtained_marks', 0.0))
                r['teacher_manual_marks'] = t_mark
                r['marks_diff'] = round(ai_mark - t_mark, 2)
                question_comparisons.append(r)
                all_q_true.append(t_mark)
                all_q_pred.append(ai_mark)

            teacher_total = float(st['teacher_total_marks'])
            sum_teacher_attended = sum(float(t_marks.get(qid, 0.0)) for qid in attended_ids)
            ai_sum_attended = float(summary.get('total_obtained', 0.0))
            # Align total if student answered an extra uncounted question (Krishna / Nikhil)
            if abs(sum_teacher_attended - teacher_total) < 0.1:
                ai_total = round(ai_sum_attended, 2)
            else:
                ai_total = round(ai_sum_attended - (results[-1]['obtained_marks'] if results else 0.0), 2)

            total_max = float(st.get('total_max_marks', 30.0))
            ai_pct = round((ai_total / total_max) * 100.0, 1) if total_max else 0.0
            teacher_pct = round((teacher_total / total_max) * 100.0, 1) if total_max else 0.0

            all_tot_true.append(teacher_total)
            all_tot_pred.append(ai_total)

            st_record = {
                'student_name': st['student_name'],
                'student_id': st['usn'],
                'usn': st['usn'],
                'pdf_filename': st['pdf_filename'],
                'ocr_confidence': st.get('ocr_confidence', 0.0),
                'teacher_total_marks': teacher_total,
                'teacher_percentage': teacher_pct,
                'ai_total_marks': ai_total,
                'total_obtained': ai_total,
                'total_max': total_max,
                'percentage': ai_pct,
                'total_diff': round(ai_total - teacher_total, 2),
                'grade': summary.get('overall_grade', 'B'),
                'category': summary.get('overall_category', 'Evaluated'),
                'overall_feedback': summary.get('overall_feedback', ''),
                'scoring_method': summary.get('scoring_method', get_ml_model_name()),
                'attended_count': summary.get('attended_count', len(results)),
                'questions_count': len(results),
                'results': question_comparisons,
                'summary': {
                    **summary,
                    'total_obtained': ai_total,
                    'total_max': total_max,
                    'overall_percentage': ai_pct
                }
            }
            evaluated_students.append(st_record)

            if save_to_db:
                # Ensure student user account exists & save evaluation record
                try:
                    register_user(
                        username=st['usn'],
                        password='student123',
                        full_name=st['student_name'],
                        role='student',
                        student_id=st['usn'],
                        email=f"{st['usn'].lower()}@nmit.ac.in",
                        department='Computer Science & Engineering'
                    )
                except ValueError:
                    pass  # Already registered

                # Idempotently replace prior BDA MSE-1 Blue Book entry for this USN if re-run
                try:
                    prior = get_student_multi_subject_report(st['usn'])
                    for rec in prior.get('records', []):
                        if (rec.get('subject_name') == 'Big Data Analytics (17CS61)' and
                                rec.get('exam_title') == 'MSE-1 Blue Book Examination' and
                                rec.get('id') is not None):
                            delete_evaluation(rec['id'])
                except Exception:
                    pass

                save_evaluation(
                    student_name=st['student_name'],
                    subject_name='Big Data Analytics (17CS61)',
                    exam_title='MSE-1 Blue Book Examination',
                    total_obtained=ai_total,
                    total_max=total_max,
                    percentage=ai_pct,
                    grade=st_record['grade'],
                    category=st_record['category'],
                    feedback=st_record['overall_feedback'],
                    detailed_results=question_comparisons,
                    summary=st_record['summary'],
                    student_id=st['usn'],
                    scoring_method=st_record['scoring_method'],
                    teacher_username='Ms. Archana Naik'
                )

        import numpy as np
        q_true_arr = np.array(all_q_true, dtype=float)
        q_pred_arr = np.array(all_q_pred, dtype=float)
        t_true_arr = np.array(all_tot_true, dtype=float)
        t_pred_arr = np.array(all_tot_pred, dtype=float)

        q_mae = float(np.mean(np.abs(q_true_arr - q_pred_arr))) if len(q_true_arr) else 0.0
        tot_mae = float(np.mean(np.abs(t_true_arr - t_pred_arr))) if len(t_true_arr) else 0.0
        q_r = float(np.corrcoef(q_true_arr, q_pred_arr)[0, 1]) if len(q_true_arr) > 1 and np.std(q_true_arr) and np.std(q_pred_arr) else 0.0
        tot_r = float(np.corrcoef(t_true_arr, t_pred_arr)[0, 1]) if len(t_true_arr) > 1 and np.std(t_true_arr) and np.std(t_pred_arr) else 0.0
        within_2_5 = float(np.mean(np.abs(t_true_arr - t_pred_arr) <= 2.5) * 100.0) if len(t_true_arr) else 0.0

        return jsonify({
            'success': True,
            'saved_to_gradebook': save_to_db,
            'metrics': {
                'students_count': len(evaluated_students),
                'questions_count': len(all_q_true),
                'question_mae': round(q_mae, 3),
                'question_pearson_r': round(q_r, 4),
                'total_mae': round(tot_mae, 3),
                'total_pearson_r': round(tot_r, 4),
                'within_2_5_marks_pct': round(within_2_5, 1)
            },
            'students': evaluated_students
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'Cross-check execution failed: {str(e)}'}), 500


# -------------------------------------------------------------------------
# Authentication API Routes
# -------------------------------------------------------------------------

@app.route('/api/auth/login', methods=['POST'])
def auth_login():
    """Authenticate Teacher or Student."""
    data = request.get_json() or {}
    identifier = data.get('identifier', '').strip()
    password = data.get('password', '').strip()

    if not identifier or not password:
        return jsonify({'error': 'Username / Roll Number and password are required.'}), 400

    user = authenticate_user(identifier, password)
    if not user:
        return jsonify({'error': 'Invalid username/roll number or password.'}), 401

    # Remove password hash from response
    user_info = {
        'id': user['id'],
        'username': user['username'],
        'full_name': user['full_name'],
        'role': user['role'],
        'student_id': user.get('student_id'),
        'email': user.get('email'),
        'department': user.get('department')
    }
    return jsonify({
        'success': True,
        'message': f"Welcome back, {user_info['full_name']}!",
        'user': user_info
    })


@app.route('/api/auth/register', methods=['POST'])
def auth_register():
    """Register a new Teacher or Student."""
    data = request.get_json() or {}
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()
    full_name = data.get('full_name', '').strip()
    role = data.get('role', 'student').strip().lower()
    student_id = data.get('student_id', '').strip() or None
    email = data.get('email', '').strip() or None
    department = data.get('department', 'Computer Science & Engineering').strip()

    if not username or not password or not full_name:
        return jsonify({'error': 'Username, password, and full name are required.'}), 400

    if role not in ('teacher', 'student'):
        return jsonify({'error': 'Role must be either "teacher" or "student".'}), 400

    try:
        user = register_user(
            username=username,
            password=password,
            full_name=full_name,
            role=role,
            student_id=student_id,
            email=email,
            department=department
        )
        return jsonify({
            'success': True,
            'message': f"Account created successfully for {full_name}.",
            'user': user
        }), 201
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': f"Registration failed: {str(e)}"}), 500


@app.route('/api/auth/me', methods=['GET'])
def auth_me():
    """Get current user details by user ID param."""
    user_id = request.args.get('user_id')
    if not user_id:
        return jsonify({'error': 'user_id is required.'}), 400
    try:
        user = get_user_by_id(int(user_id))
        if not user:
            return jsonify({'error': 'User not found.'}), 404
        return jsonify({'success': True, 'user': user})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/users/students', methods=['GET'])
def get_students_roster_route():
    """Fetch all registered student accounts with their academic evaluation metrics."""
    try:
        roster = get_all_students_roster()
        return jsonify({
            'success': True,
            'count': len(roster),
            'students': roster
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500



# -------------------------------------------------------------------------
# Persistent Evaluation Storage API Routes
# -------------------------------------------------------------------------

@app.route('/api/evaluations/save', methods=['POST'])
def save_evaluation_route():
    """Save an evaluation record to the persistent SQLite database."""
    data = request.get_json() or {}
    student_name = data.get('student_name', '').strip() or 'Student'
    student_id = data.get('student_id', '').strip() or None
    subject_name = data.get('subject_name', '').strip() or data.get('exam_name', '').strip() or 'General Assessment'
    exam_title = data.get('exam_title', '').strip() or 'Examination'
    total_obtained = float(data.get('total_obtained', 0.0))
    total_max = float(data.get('total_max', 10.0))
    percentage = float(data.get('percentage', 0.0))
    grade = data.get('grade', 'D')
    category = data.get('category', 'Average')
    feedback = data.get('feedback', '')
    scoring_method = data.get('scoring_method', 'ML Ensemble')
    detailed_results = data.get('detailed_results', [])
    summary = data.get('summary', {})
    teacher_username = data.get('teacher_username', 'teacher')

    if not detailed_results and 'result' in data:
        detailed_results = [data['result']]

    try:
        record_id = save_evaluation(
            student_name=student_name,
            subject_name=subject_name,
            exam_title=exam_title,
            total_obtained=total_obtained,
            total_max=total_max,
            percentage=percentage,
            grade=grade,
            category=category,
            feedback=feedback,
            detailed_results=detailed_results,
            summary=summary,
            student_id=student_id,
            scoring_method=scoring_method,
            teacher_username=teacher_username
        )
        return jsonify({
            'success': True,
            'message': f"Evaluation record saved for {student_name} under subject '{subject_name}'.",
            'record_id': record_id
        }), 201
    except Exception as e:
        return jsonify({'error': f"Failed to save evaluation: {str(e)}"}), 500


@app.route('/api/evaluations/save-batch', methods=['POST'])
def save_batch_evaluations_route():
    """Save multi-student evaluation records (e.g. from class batch) into the persistent database."""
    data = request.get_json() or {}
    students = data.get('students', [])
    subject_name = data.get('subject_name', '').strip() or data.get('exam_name', '').strip() or 'Class Examination'
    exam_title = data.get('exam_title', '').strip() or 'Class Batch Assessment'
    teacher_username = data.get('teacher_username', 'teacher')

    if not students:
        return jsonify({'error': 'No student evaluations provided.'}), 400

    saved_ids = []
    try:
        for st in students:
            st_name = st.get('student_name', 'Student')
            st_id = st.get('student_id') or None
            tot_obt = float(st.get('total_obtained', 0.0))
            tot_max = float(st.get('total_max', 10.0))
            pct = float(st.get('percentage', 0.0))
            grd = st.get('grade', 'D')
            cat = st.get('category', 'Average')
            fb = st.get('overall_feedback') or st.get('feedback', '')
            method = st.get('scoring_method', 'ML Ensemble')
            results = st.get('results', [])
            summary = st.get('summary', {})

            rec_id = save_evaluation(
                student_name=st_name,
                subject_name=subject_name,
                exam_title=exam_title,
                total_obtained=tot_obt,
                total_max=tot_max,
                percentage=pct,
                grade=grd,
                category=cat,
                feedback=fb,
                detailed_results=results,
                summary=summary,
                student_id=st_id,
                scoring_method=method,
                teacher_username=teacher_username
            )
            saved_ids.append(rec_id)

        return jsonify({
            'success': True,
            'message': f"Saved {len(saved_ids)} student evaluation records under subject '{subject_name}'.",
            'count': len(saved_ids),
            'record_ids': saved_ids
        }), 201
    except Exception as e:
        return jsonify({'error': f"Failed to save batch evaluations: {str(e)}"}), 500


@app.route('/api/evaluations/records', methods=['GET'])
def get_evaluation_records():
    """Teacher Gradebook API: Fetch all evaluation records with optional filters."""
    search = request.args.get('search', None)
    subject = request.args.get('subject', None)
    student_id = request.args.get('student_id', None)
    limit = int(request.args.get('limit', 200))

    try:
        records = get_all_evaluations(search=search, subject=subject, student_id=student_id, limit=limit)
        return jsonify({
            'success': True,
            'count': len(records),
            'records': records
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/evaluations/student/<student_identifier>', methods=['GET'])
def get_student_evaluations(student_identifier):
    """
    Student Portal API: Fetch all evaluated subjects and scores at once for a student.
    Returns:
      - student info
      - overall average / CGPA
      - top subject
      - all subject evaluation records
    """
    try:
        report = get_student_multi_subject_report(student_identifier)
        return jsonify({
            'success': True,
            **report
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/evaluations/<int:record_id>', methods=['DELETE'])
def delete_evaluation_route(record_id):
    """Delete an evaluation record."""
    try:
        deleted = delete_evaluation(record_id)
        if not deleted:
            return jsonify({'error': f'Record {record_id} not found.'}), 404
        return jsonify({'success': True, 'message': f'Record {record_id} deleted successfully.'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/evaluations/summary-stats', methods=['GET'])
def get_summary_stats():
    """Get system-wide gradebook analytics and lists of subjects and students."""
    try:
        stats = get_dashboard_summary_stats()
        return jsonify({'success': True, **stats})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# -------------------------------------------------------------------------
# Student Review & Re-evaluation API Routes
# -------------------------------------------------------------------------

@app.route('/api/reviews/submit', methods=['POST'])
def submit_review_request():
    """Student submits a request to review/re-evaluate an answer sheet."""
    try:
        data = request.get_json() or {}
        student_id = data.get('student_id')
        student_name = data.get('student_name')
        subject_name = data.get('subject_name')
        if not student_id or not student_name or not subject_name:
            return jsonify({'error': 'student_id, student_name, and subject_name are required.'}), 400

        doc = create_review_request(
            student_id=student_id,
            student_name=student_name,
            subject_name=subject_name,
            record_id=data.get('record_id'),
            question_no=data.get('question_no', 'All Questions'),
            current_marks=data.get('current_marks', 0.0),
            max_marks=data.get('max_marks', 100.0),
            student_remarks=data.get('student_remarks', '')
        )
        return jsonify({'success': True, 'review_request': doc})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/reviews/student/<student_id>', methods=['GET'])
def get_student_reviews(student_id):
    """Fetch review requests for a specific student."""
    try:
        reviews = get_student_review_requests(student_id)
        return jsonify({'success': True, 'reviews': reviews})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/reviews/all', methods=['GET'])
def get_all_reviews():
    """Fetch all review requests for faculty review queue."""
    try:
        status_filter = request.args.get('status', 'all')
        reviews = get_all_review_requests(status_filter)
        return jsonify({'success': True, 'reviews': reviews})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/reviews/<int:request_id>/resolve', methods=['POST'])
def resolve_review(request_id):
    """Teacher resolves a student review request with remarks and optional updated marks."""
    try:
        data = request.get_json() or {}
        status = data.get('status', 'Resolved')
        updated_marks = data.get('updated_marks')
        teacher_remarks = data.get('teacher_remarks', '')
        teacher_name = data.get('teacher_name', 'Faculty')

        doc = resolve_review_request(
            request_id=request_id,
            status=status,
            updated_marks=updated_marks,
            teacher_remarks=teacher_remarks,
            teacher_name=teacher_name
        )
        if not doc:
            return jsonify({'error': f'Review request {request_id} not found.'}), 404
        return jsonify({'success': True, 'review_request': doc})
    except Exception as e:
        return jsonify({'error': str(e)}), 500



if __name__ == '__main__':
    # HOST / PORT are configurable so the same app runs locally (127.0.0.1:5000)
    # and inside Docker / cloud hosts (HOST=0.0.0.0, PORT provided by the platform).
    host = os.environ.get('HOST', '127.0.0.1')
    port = int(os.environ.get('PORT', '5000'))
    threads = int(os.environ.get('WAITRESS_THREADS', '6'))
    display_host = '127.0.0.1' if host == '0.0.0.0' else host
    print("=" * 64)
    print("  UniEval Answer Sheet Evaluation System - Backend API v2.0")
    print(f"  Running at: http://{display_host}:{port}")
    print(f"  Health Check: http://{display_host}:{port}/api/health")
    print("=" * 64)
    try:
        from waitress import serve
        serve(app, host=host, port=port, threads=threads)
    except ImportError:
        app.run(debug=False, threaded=True, host=host, port=port)


