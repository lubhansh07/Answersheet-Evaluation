"""
similarity.py
-------------
Similarity & Semantic Computation Module.
Computes:
  1. TF-IDF Cosine Similarity (sparse matrix n-grams)
  2. Synonym-Aware Keyword Coverage (WordNet Synsets)
  3. Length Adequacy (ratio comparison)
  4. Factual Negation / Contradiction Check
"""

import re
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity as sklearn_cosine_similarity
from .feature_extractor import get_tfidf_vectors
from .preprocessor import get_keywords, get_synonyms, preprocess


def compute_cosine_similarity(vec1, vec2) -> float:
    """
    Compute cosine similarity between two TF-IDF sparse vectors.
    """
    try:
        score = sklearn_cosine_similarity(vec1, vec2)[0][0]
        return float(np.clip(score, 0.0, 1.0))
    except Exception:
        return 0.0


def compute_synonym_keyword_coverage(model_text: str, student_text: str) -> dict:
    """
    Measure what fraction of model-answer keywords appear in the student answer,
    accepting direct matches or valid WordNet synonyms.
    """
    model_keywords = set(get_keywords(model_text))
    student_tokens = set(preprocess(student_text).split())

    if not model_keywords:
        return {
            'score': 0.0,
            'matched_keywords': [],
            'missing_keywords': [],
            'synonym_matched': [],
            'total_keywords': 0
        }

    matched = set()
    synonym_matched = []
    missing = set()

    for kw in model_keywords:
        if kw in student_tokens:
            matched.add(kw)
        else:
            # Check if any synonym is present in student tokens
            syns = get_synonyms(kw)
            syn_hits = syns & student_tokens
            if syn_hits:
                matched.add(kw)
                synonym_matched.append(f"{kw} (via '{list(syn_hits)[0]}')")
            else:
                missing.add(kw)

    score = len(matched) / len(model_keywords) if model_keywords else 0.0

    return {
        'score': float(round(score, 4)),
        'matched_keywords': sorted(matched),
        'missing_keywords': sorted(missing),
        'synonym_matched': sorted(synonym_matched),
        'total_keywords': len(model_keywords)
    }


def compute_length_adequacy(model_text: str, student_text: str) -> float:
    """
    Score how adequately long the student answer is relative to the model answer.
    Capped at 1.0 so verbosity isn't rewarded.
    """
    m_tokens = len(model_text.split()) if model_text else 1
    s_tokens = len(student_text.split()) if student_text else 0

    if m_tokens == 0:
        return 1.0

    ratio = s_tokens / m_tokens
    # Give full credit if student covers at least 80% length with good content
    adequacy = min(ratio / 0.85, 1.0)
    return float(round(np.clip(adequacy, 0.0, 1.0), 4))


def detect_negation_inconsistencies(model_raw: str, student_raw: str) -> float:
    """
    Detect if student inverted key propositions with negative modifiers ('not', 'never', 'no').
    Returns a multiplier penalty between 0.85 and 1.0.
    """
    m_not = bool(re.search(r'\b(not|never|no|cannot|neither|nor)\b', model_raw.lower()))
    s_not = bool(re.search(r'\b(not|never|no|cannot|neither|nor)\b', student_raw.lower()))

    # If model is assertive and student introduces negation words on a short answer, apply slight caution penalty
    if not m_not and s_not and len(student_raw.split()) < 15:
        return 0.90
    return 1.0


def compute_full_similarity(model_raw: str, student_raw: str,
                            model_processed: str = None,
                            student_processed: str = None) -> dict:
    """
    Compute all similarity components with synonym-awareness and negation check.
    """
    if model_processed is None:
        model_processed = preprocess(model_raw)
    if student_processed is None:
        student_processed = preprocess(student_raw)

    # Handle edge case: empty student answer
    if not student_processed.strip():
        model_kws = get_keywords(model_raw)
        return {
            'cosine_similarity': 0.0,
            'keyword_coverage': 0.0,
            'length_adequacy': 0.0,
            'matched_keywords': [],
            'missing_keywords': model_kws,
            'synonym_matched': [],
            'total_keywords': len(model_kws)
        }

    # 1. TF-IDF Cosine Similarity
    try:
        vec1, vec2, vectorizer = get_tfidf_vectors(model_processed, student_processed)
        cosine_sim = compute_cosine_similarity(vec1, vec2)
    except Exception:
        cosine_sim = 0.0

    # 2. Synonym-Aware Keyword Coverage
    kw_result = compute_synonym_keyword_coverage(model_raw, student_raw)

    # 3. Length Adequacy
    length_score = compute_length_adequacy(model_raw, student_raw)

    # 4. Negation adjustment
    neg_factor = detect_negation_inconsistencies(model_raw, student_raw)
    adjusted_cosine = round(cosine_sim * neg_factor, 4)

    return {
        'cosine_similarity': adjusted_cosine,
        'keyword_coverage': kw_result['score'],
        'length_adequacy': length_score,
        'matched_keywords': kw_result['matched_keywords'],
        'missing_keywords': kw_result['missing_keywords'],
        'synonym_matched': kw_result['synonym_matched'],
        'total_keywords': kw_result['total_keywords']
    }
