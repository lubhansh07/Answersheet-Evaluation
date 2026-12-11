"""
evaluator.py
------------
Marks Calculation, Granular Feedback & Grade Assignment Module.
Features:
  - Supports ML-based scoring (RandomForest) with trained models
  - Synonym-aware heuristic fallback with customizable rubric weights
  - Granular pedagogical feedback generation
  - Multi-question batch evaluation
"""

import os
import re
import joblib
import numpy as np

from .preprocessor import preprocess, get_keywords
from .similarity import compute_full_similarity

# ML Model Paths
_MODELS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'models')
_MODEL_PATH = os.path.join(_MODELS_DIR, 'answer_scorer.pkl')
_SCALER_PATH = os.path.join(_MODELS_DIR, 'feature_scaler.pkl')

_ml_model = None
_ml_scaler = None
_ml_ready = None


def _load_ml_model():
    global _ml_model, _ml_scaler, _ml_ready
    if _ml_ready is not None:
        return _ml_ready

    if os.path.exists(_MODEL_PATH) and os.path.exists(_SCALER_PATH):
        try:
            _ml_model = joblib.load(_MODEL_PATH)
            _ml_scaler = joblib.load(_SCALER_PATH)
            _ml_ready = True
        except Exception:
            _ml_ready = False
    else:
        _ml_ready = False

    return _ml_ready


def reload_ml_model() -> bool:
    """Force reload of trained ML artifacts from disk."""
    global _ml_ready
    _ml_ready = None
    return _load_ml_model()


def is_ml_model_ready() -> bool:
    return _load_ml_model()


def get_ml_model_name() -> str:
    if is_ml_model_ready() and _ml_model:
        name = _ml_model.__class__.__name__.replace('Regressor', '')
        return f"{name} (Trained ML)"
    return "Synonym-Aware NLP Ensemble"


GRADE_THRESHOLDS = [
    (0.90, 'A+', 'Excellent',     'Outstanding answer! Comprehensive, accurate, and conceptually thorough.'),
    (0.75, 'A',  'Good',          'Strong answer demonstrating solid conceptual understanding.'),
    (0.60, 'B',  'Average',       'Satisfactory answer. Covers basic points but lacks key depth.'),
    (0.40, 'C',  'Below Average', 'Needs improvement. Several key concepts or explanations are missing.'),
    (0.00, 'D',  'Poor',          'Insufficient answer. Major concepts are absent or incomplete.'),
]

DEFAULT_WEIGHTS = {
    'cosine_similarity': 0.50,
    'keyword_coverage':  0.35,
    'length_adequacy':   0.15,
}


def get_grade(score_ratio: float) -> dict:
    for threshold, grade, category, feedback in GRADE_THRESHOLDS:
        if score_ratio >= threshold:
            return {'grade': grade, 'category': category, 'feedback': feedback}
    return {'grade': 'D', 'category': 'Poor', 'feedback': 'Insufficient answer.'}


def _multiple_choice_result(question: str, model_answer: str, student_answer: str,
                             max_marks: float) -> dict | None:
    if max_marks > 1.0:
        return None

    option_pattern = re.compile(r'^\s*(?:(?:option|answer)\s*)?([A-D])\s*[\.\)\:]?\s*$', re.IGNORECASE)
    expected_match = option_pattern.fullmatch(model_answer)
    selected_match = option_pattern.fullmatch(student_answer)
    if not expected_match or not selected_match:
        return None

    expected = expected_match.group(1).upper()
    selected = selected_match.group(1).upper()
    correct = selected == expected
    score = 1.0 if correct else 0.0
    grade_info = get_grade(score)
    return {
        'question': question,
        'max_marks': max_marks,
        'obtained_marks': round(score * max_marks, 2),
        'percentage': score * 100,
        'final_score': score,
        'grade': grade_info['grade'],
        'category': grade_info['category'],
        'feedback': 'Correct option.' if correct else f'Incorrect option. The correct answer is {expected}.',
        'feedback_details': ['The selected option matches the answer key.'] if correct else ['The selected option does not match the answer key.'],
        'scoring_method': 'Exact Multiple-Choice Match',
        'breakdown': {
            'cosine_similarity': score * 100,
            'keyword_coverage': score * 100,
            'length_adequacy': score * 100
        },
        'keywords': {
            'matched': [expected] if correct else [],
            'missing': [] if correct else [expected],
            'synonym_matched': [],
            'total': 1
        },
        'preprocessing': {
            'model_processed': expected,
            'student_processed': selected
        },
        'choice': {
            'expected': expected,
            'selected': selected
        }
    }


def generate_pedagogical_feedback(sim: dict, percentage: float) -> list[str]:
    """
    Generate actionable advice for students explaining marks rationale.
    """
    feedback_points = []

    # Keyword coverage analysis
    matched_count = len(sim.get('matched_keywords', []))
    missing_count = len(sim.get('missing_keywords', []))
    synonym_hits = sim.get('synonym_matched', [])

    if missing_count == 0 and matched_count > 0:
        feedback_points.append("All key technical terms and concepts were successfully identified.")
    elif missing_count > 0:
        missing_sample = ', '.join(sim['missing_keywords'][:4])
        feedback_points.append(f"Missing core concepts: consider reviewing [{missing_sample}].")

    if synonym_hits:
        feedback_points.append(f"Good vocabulary usage: recognized synonyms for {len(synonym_hits)} concept(s).")

    # Length adequacy analysis
    length_score = sim.get('length_adequacy', 1.0)
    if length_score < 0.5:
        feedback_points.append("Answer is substantially brief; provide more detailed explanations and examples.")
    elif length_score >= 0.9 and percentage >= 75:
        feedback_points.append("Appropriate answer depth and structural completeness.")

    if not feedback_points:
        feedback_points.append("Review the reference answer to strengthen conceptual accuracy.")

    return feedback_points


def _summarize_text_brief(text: str, max_chars: int = 240) -> str:
    """Create a clean, readable 1-2 sentence summary from an answer (handles OCR whitespace/noise)."""
    if not text or not text.strip():
        return "No response written for this question."
    # Clean pipe artifacts / excessive punctuation from OCR
    cleaned = re.sub(r'[|_~`]+', ' ', text)
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    # Split into sentences/clauses
    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', cleaned) if len(s.strip().split()) >= 3]
    if not sentences:
        snippet = cleaned[:max_chars].strip()
        return snippet + ('...' if len(cleaned) > max_chars else '')
    summary = sentences[0]
    if len(sentences) > 1 and len(summary) < max_chars * 0.65:
        summary = f"{summary} {sentences[1]}"
    if len(summary) > max_chars:
        summary = summary[:max_chars - 3].rsplit(' ', 1)[0] + '...'
    return summary


def generate_answer_brief(question: str, model_answer: str, student_answer: str,
                          sim: dict, obtained_marks: float, max_marks: float,
                          percentage: float, grade_info: dict, attended: bool = True) -> dict:
    """
    Generate a structured per-question Answer Brief detailing what the student wrote,
    what key concepts were covered vs missed, and why the specific marks were awarded.
    """
    q_label = (question or 'Question').strip()
    if not attended:
        return {
            'attended': False,
            'student_summary': 'Student did not attempt or left this question blank.',
            'expected_summary': _summarize_text_brief(model_answer, 180),
            'strengths': 'None — question was unattempted.',
            'gaps': 'All key concepts from the answer key were missed because no response was submitted.',
            'marks_rationale': f"Awarded 0 / {max_marks} marks (Unattempted) for {q_label}."
        }

    matched = sim.get('matched_keywords', [])
    missing = sim.get('missing_keywords', [])
    syn_hits = sim.get('synonym_matched', [])

    student_summary = _summarize_text_brief(student_answer, 240)
    expected_summary = _summarize_text_brief(model_answer, 180)

    if matched:
        top_matched = ', '.join(matched[:6])
        strengths = f"Covered {len(matched)}/{sim.get('total_keywords', len(matched))} core concepts ({top_matched})."
        if syn_hits:
            strengths += f" Equivalent phrasing recognized for {len(syn_hits)} term(s)."
    else:
        strengths = "Partial relevant phrasing detected, though exact technical keywords were limited."

    if missing:
        top_missing = ', '.join(missing[:5])
        gaps = f"Missing or under-explained concepts: {top_missing}."
    else:
        gaps = "No major conceptual gaps; all key rubric terms were addressed."

    word_count = len(student_answer.split())
    marks_rationale = (
        f"Scored {obtained_marks} / {max_marks} marks ({percentage:.1f}%, Grade {grade_info['grade']} — {grade_info['category']}). "
        f"Response contained {word_count} words with {round(sim.get('cosine_similarity', 0)*100, 1)}% semantic alignment "
        f"and {round(sim.get('keyword_coverage', 0)*100, 1)}% keyword coverage. "
        f"{strengths} {gaps if missing else ''}"
    ).strip()

    return {
        'attended': True,
        'student_summary': student_summary,
        'expected_summary': expected_summary,
        'strengths': strengths,
        'gaps': gaps,
        'marks_rationale': marks_rationale
    }


def evaluate(question: str, model_answer: str, student_answer: str,
             max_marks: float = 10.0,
             custom_weights: dict = None,
             question_id: str = None) -> dict:
    """
    Full evaluation pipeline for a single question.
    """
    max_marks = float(max_marks)
    mcq_result = _multiple_choice_result(question, model_answer, student_answer, max_marks)
    if mcq_result is not None:
        mcq_result['attended'] = True
        mcq_result['is_unattempted'] = False
        if question_id:
            mcq_result['question_id'] = question_id
        mcq_result['answer_brief'] = {
            'attended': True,
            'student_summary': f"Selected Option {mcq_result['choice']['selected']}.",
            'expected_summary': f"Correct Option {mcq_result['choice']['expected']}.",
            'strengths': mcq_result['feedback'],
            'gaps': '' if mcq_result['obtained_marks'] > 0 else f"Expected Option {mcq_result['choice']['expected']}.",
            'marks_rationale': f"Scored {mcq_result['obtained_marks']} / {max_marks} marks ({mcq_result['feedback']})."
        }
        return mcq_result

    weights = custom_weights or DEFAULT_WEIGHTS

    # Ensure weights sum to 1.0
    total_w = sum(weights.values())
    if total_w > 0:
        norm_weights = {k: v / total_w for k, v in weights.items()}
    else:
        norm_weights = DEFAULT_WEIGHTS

    # 1. Preprocess
    model_processed = preprocess(model_answer)
    student_processed = preprocess(student_answer)

    # If student answer is empty / unattempted, immediately award 0 marks
    if not student_answer.strip() or not student_processed.strip():
        kw_list = get_keywords(model_processed)
        empty_sim = {'matched_keywords': [], 'missing_keywords': kw_list, 'synonym_matched': [], 'total_keywords': len(kw_list), 'cosine_similarity': 0.0, 'keyword_coverage': 0.0}
        brief = generate_answer_brief(question, model_answer, '', empty_sim, 0.0, max_marks, 0.0, {'grade': 'D', 'category': 'Unattempted'}, attended=False)
        res_empty = {
            'question': question,
            'max_marks': max_marks,
            'obtained_marks': 0.0,
            'percentage': 0.0,
            'final_score': 0.0,
            'grade': 'D',
            'category': 'Unattempted',
            'attended': False,
            'is_unattempted': True,
            'feedback': 'Question was skipped or left blank.',
            'feedback_details': ['No answer content provided for this question.'],
            'answer_brief': brief,
            'scoring_method': 'Unattempted',
            'breakdown': {
                'cosine_similarity': 0.0,
                'keyword_coverage': 0.0,
                'length_adequacy': 0.0
            },
            'keywords': {
                'matched': [],
                'missing': kw_list,
                'synonym_matched': [],
                'total': len(kw_list)
            },
            'preprocessing': {
                'model_processed': model_processed,
                'student_processed': ''
            }
        }
        if question_id:
            res_empty['question_id'] = question_id
        return res_empty

    # 2. Similarity computation (with synonym-awareness)
    sim = compute_full_similarity(model_answer, student_answer, model_processed, student_processed)

    # 3. Calculate score
    heuristic_score = round(
        sim['cosine_similarity'] * norm_weights.get('cosine_similarity', 0.5) +
        sim['keyword_coverage']  * norm_weights.get('keyword_coverage', 0.35) +
        sim['length_adequacy']   * norm_weights.get('length_adequacy', 0.15),
        4
    )

    if is_ml_model_ready():
        from .ml_scorer import extract_features
        try:
            feats = extract_features(model_answer, student_answer)
            feats_s = _ml_scaler.transform([feats])
            raw_ml = float(_ml_model.predict(feats_s)[0])
            ml_score = min(max(raw_ml, 0.0), 1.0)

            # If completely off-topic (no keyword matches, 0 cosine similarity and very low ML score), award 0
            if ml_score < 0.05 and sim['cosine_similarity'] == 0.0 and len(sim.get('matched_keywords', [])) == 0:
                final_score = 0.0
            else:
                if custom_weights:
                    combined = 0.50 * ml_score + 0.50 * heuristic_score
                else:
                    combined = 0.85 * ml_score + 0.15 * heuristic_score
                if heuristic_score >= 0.80 and combined < heuristic_score:
                    final_score = round(heuristic_score * 0.95, 4)
                else:
                    final_score = round(combined, 4)

            model_type = _ml_model.__class__.__name__.replace('Regressor', '')
            scoring_method = f'ML Ensemble ({model_type})'
        except Exception:
            final_score = heuristic_score
            scoring_method = 'Heuristic (Synonym-Aware TF-IDF)'
    else:
        final_score = heuristic_score
        scoring_method = 'Heuristic (Synonym-Aware TF-IDF)'

    final_score = min(max(final_score, 0.0), 1.0)
    obtained_marks = round(final_score * max_marks, 2)
    percentage = round(final_score * 100, 2)
    grade_info = get_grade(final_score)
    feedback_details = generate_pedagogical_feedback(sim, percentage)
    answer_brief = generate_answer_brief(
        question, model_answer, student_answer, sim,
        obtained_marks, max_marks, percentage, grade_info, attended=True
    )

    res = {
        'question': question,
        'model_answer': model_answer,
        'student_answer': student_answer,
        'max_marks': max_marks,
        'obtained_marks': obtained_marks,
        'percentage': percentage,
        'final_score': final_score,
        'grade': grade_info['grade'],
        'category': grade_info['category'],
        'attended': True,
        'is_unattempted': False,
        'feedback': answer_brief['marks_rationale'],
        'feedback_details': feedback_details,
        'answer_brief': answer_brief,
        'scoring_method': scoring_method,
        'breakdown': {
            'cosine_similarity': round(sim['cosine_similarity'] * 100, 2),
            'keyword_coverage':  round(sim['keyword_coverage'] * 100, 2),
            'length_adequacy':   round(sim['length_adequacy'] * 100, 2),
        },
        'keywords': {
            'matched': sim['matched_keywords'],
            'missing': sim['missing_keywords'],
            'synonym_matched': sim.get('synonym_matched', []),
            'total': sim['total_keywords'],
        },
        'preprocessing': {
            'model_processed': model_processed,
            'student_processed': student_processed,
        }
    }
    if question_id:
        res['question_id'] = question_id
    return res


def batch_evaluate(questions: list, max_marks_per_question: float = 10.0, custom_weights: dict = None) -> dict:
    """
    Evaluate a list of questions in one batch run.
    Handles variable max_marks per question and tracks attended vs unattempted questions.
    """
    results = []
    total_obtained = 0.0
    total_max = 0.0
    attended_count = 0
    unattempted_count = 0

    for i, q in enumerate(questions):
        max_m = float(q.get('max_marks', max_marks_per_question))
        qid = q.get('question_id') or f'Q{i+1}'
        res = evaluate(
            question=q.get('question', f'Question {i+1}'),
            model_answer=q.get('model_answer', ''),
            student_answer=q.get('student_answer', ''),
            max_marks=max_m,
            custom_weights=custom_weights,
            question_id=qid
        )
        results.append(res)
        total_obtained += res['obtained_marks']
        total_max += max_m
        if res.get('attended', True):
            attended_count += 1
        else:
            unattempted_count += 1

    ratio = total_obtained / total_max if total_max > 0 else 0
    overall_pct = round(ratio * 100, 2)
    overall_grade = get_grade(ratio)

    return {
        'results': results,
        'summary': {
            'total_obtained': round(total_obtained, 2),
            'total_max': round(total_max, 2),
            'overall_percentage': overall_pct,
            'overall_grade': overall_grade['grade'],
            'overall_category': overall_grade['category'],
            'overall_feedback': f"Evaluated {attended_count} attended question(s) ({unattempted_count} unattempted). {overall_grade['feedback']}",
            'num_questions': len(questions),
            'attended_count': attended_count,
            'unattempted_count': unattempted_count,
            'scoring_method': get_ml_model_name()
        }
    }
