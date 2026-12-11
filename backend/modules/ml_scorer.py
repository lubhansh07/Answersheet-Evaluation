"""
ml_scorer.py
------------
Enhanced 22-Dimensional Feature Extraction for High-Accuracy ML Answer Scoring.

Extracts 22 continuous, highly-discriminative features capturing:
  1. TF-IDF Cosine Similarity (Word Unigram + Bigram)
  2. Character Trigram Similarity (OCR & Typo Noise Tolerant)
  3. Character Bigram Similarity
  4. Character 4-gram Similarity
  5. Keyword Coverage Ratio (with WordNet Synset Expansion)
  6. Synonym Coverage Ratio
  7. Directional Model Containment Ratio (Model Lemmatized terms in Student)
  8. Exact Word Token Overlap (Jaccard)
  9. Lemmatized Token Overlap (Jaccard)
  10. Bigram Sequence Overlap
  11. Trigram Sequence Overlap
  12. Longest Common Subsequence (LCS) Ratio
  13. ROUGE-1 F1 Score (Unigram Recall-Precision Harmonic Mean)
  14. ROUGE-2 F1 Score (Bigram Recall-Precision Harmonic Mean)
  15. ROUGE-L F1 Score (Longest Common Subsequence F1)
  16. Modified BLEU Score (with Brevity Penalty)
  17. Jaro-Winkler String Similarity (Typo & Morphological Alignment)
  18. Token-Sort Levenshtein Ratio
  19. BM25-Style Term Relevance Score
  20. Length Adequacy (Smooth Logarithmic Saturation)
  21. Content Density / Type-Token Ratio (Vocabulary Richness)
  22. Negation & Contradiction Alignment (Modifier Consistency)
"""

import os
import re
import math
from collections import Counter

os.environ.setdefault('LOKY_MAX_CPU_COUNT', str(os.cpu_count() or 4))

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity as sk_cosine

from modules.preprocessor import preprocess, get_keywords, get_synonyms
from modules.similarity import detect_negation_inconsistencies


# ─────────────────────────────────────────────────────────────────────
# Private Utility & NLP Functions
# ─────────────────────────────────────────────────────────────────────

def _clean(text: str) -> str:
    """Lowercase and strip extra whitespace."""
    return re.sub(r'\s+', ' ', text.lower().strip())


def _words(text: str) -> list[str]:
    """Extract list of lowercase alpha-numeric words."""
    return re.findall(r'[a-z0-9]+', text.lower())


def _word_set(text: str) -> set:
    """Return a set of words from text."""
    return set(_words(text))


def _ngrams(tokens: list, n: int = 2) -> list:
    """Return list of consecutive n-grams from a token list."""
    if len(tokens) < n:
        return []
    return [tuple(tokens[i:i+n]) for i in range(len(tokens) - n + 1)]


def _char_ngrams(text: str, n: int = 3) -> set:
    """Return a set of character n-grams from stripped text."""
    t = re.sub(r'\s+', '', text.lower())
    return set(t[i:i+n] for i in range(len(t) - n + 1)) if len(t) >= n else set()


def _jaccard(set_a: set, set_b: set) -> float:
    """Jaccard similarity between two sets."""
    if not set_a and not set_b:
        return 1.0
    union = set_a | set_b
    return len(set_a & set_b) / len(union) if union else 0.0


def _lcs_length(a: list, b: list) -> int:
    """Compute Longest Common Subsequence length between two token lists."""
    m, n = len(a), len(b)
    if m == 0 or n == 0:
        return 0
    dp = [0] * (n + 1)
    for i in range(1, m + 1):
        prev = 0
        for j in range(1, n + 1):
            temp = dp[j]
            if a[i - 1] == b[j - 1]:
                dp[j] = prev + 1
            else:
                dp[j] = max(dp[j], dp[j - 1])
            prev = temp
    return dp[n]


def _rouge_scores(model_tokens: list, student_tokens: list, n: int = 1) -> float:
    """Compute ROUGE-N F1 score."""
    if not model_tokens or not student_tokens:
        return 0.0
    if n == 1:
        m_ngrams = model_tokens
        s_ngrams = student_tokens
    else:
        m_ngrams = _ngrams(model_tokens, n)
        s_ngrams = _ngrams(student_tokens, n)

    if not m_ngrams or not s_ngrams:
        return 0.0

    m_counts = Counter(m_ngrams)
    s_counts = Counter(s_ngrams)

    overlap = sum(min(count, s_counts.get(ng, 0)) for ng, count in m_counts.items())
    if overlap == 0:
        return 0.0

    precision = overlap / len(s_ngrams)
    recall = overlap / len(m_ngrams)
    return (2.0 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0


def _rouge_l_score(model_tokens: list, student_tokens: list) -> float:
    """Compute ROUGE-L F1 score based on Longest Common Subsequence."""
    if not model_tokens or not student_tokens:
        return 0.0
    lcs = _lcs_length(model_tokens, student_tokens)
    if lcs == 0:
        return 0.0
    precision = lcs / len(student_tokens)
    recall = lcs / len(model_tokens)
    return (2.0 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0


def _bleu_score(model_tokens: list, student_tokens: list) -> float:
    """Compute modified BLEU-2 score with smooth brevity penalty."""
    if not model_tokens or not student_tokens:
        return 0.0

    p_scores = []
    for n in (1, 2):
        m_ngrams = Counter(model_tokens if n == 1 else _ngrams(model_tokens, n))
        s_ngrams = Counter(student_tokens if n == 1 else _ngrams(student_tokens, n))
        if not s_ngrams or not m_ngrams:
            p_scores.append(0.01)
            continue
        clipped = sum(min(count, m_ngrams.get(ng, 0)) for ng, count in s_ngrams.items())
        p = max(clipped / sum(s_ngrams.values()), 0.01)
        p_scores.append(p)

    geo_mean = math.exp(0.5 * math.log(p_scores[0]) + 0.5 * math.log(p_scores[1]))
    # Brevity penalty
    c = len(student_tokens)
    r = len(model_tokens)
    bp = math.exp(1 - r / c) if c < r and c > 0 else 1.0
    return min(max(bp * geo_mean, 0.0), 1.0)


def _jaro_winkler(s1: str, s2: str, p: float = 0.1) -> float:
    """Compute Jaro-Winkler string distance."""
    if s1 == s2:
        return 1.0
    len1, len2 = len(s1), len(s2)
    if len1 == 0 or len2 == 0:
        return 0.0

    max_dist = math.floor(max(len1, len2) / 2) - 1
    if max_dist < 0:
        max_dist = 0

    match1 = [False] * len1
    match2 = [False] * len2
    matches = 0

    for i in range(len1):
        start = max(0, i - max_dist)
        end = min(i + max_dist + 1, len2)
        for j in range(start, end):
            if match2[j] or s1[i] != s2[j]:
                continue
            match1[i] = True
            match2[j] = True
            matches += 1
            break

    if matches == 0:
        return 0.0

    t = 0
    k = 0
    for i in range(len1):
        if not match1[i]:
            continue
        while not match2[k]:
            k += 1
        if s1[i] != s2[k]:
            t += 1
        k += 1
    transpositions = t / 2.0

    jaro = ((matches / len1) + (matches / len2) + ((matches - transpositions) / matches)) / 3.0

    # Winkler prefix boost (up to 4 chars)
    prefix = 0
    for i in range(min(4, min(len1, len2))):
        if s1[i] == s2[i]:
            prefix += 1
        else:
            break

    return jaro + prefix * p * (1.0 - jaro)


def _levenshtein_ratio(s1: str, s2: str) -> float:
    """Compute normalized token-sorted Levenshtein distance ratio."""
    if s1 == s2:
        return 1.0
    w1 = sorted(_words(s1))
    w2 = sorted(_words(s2))
    s1_sorted = " ".join(w1)
    s2_sorted = " ".join(w2)

    m, n = len(s1_sorted), len(s2_sorted)
    if m == 0 or n == 0:
        return 0.0

    dp = list(range(n + 1))
    for i in range(1, m + 1):
        new_dp = [i] + [0] * n
        for j in range(1, n + 1):
            if s1_sorted[i - 1] == s2_sorted[j - 1]:
                new_dp[j] = dp[j - 1]
            else:
                new_dp[j] = 1 + min(dp[j], new_dp[j - 1], dp[j - 1])
        dp = new_dp

    dist = dp[n]
    return max(0.0, 1.0 - dist / max(m, n))


def _bm25_sim(model_tokens: list, student_tokens: list, k1: float = 1.5, b: float = 0.75) -> float:
    """Compute BM25 relevance score between model and student answer."""
    if not model_tokens or not student_tokens:
        return 0.0

    s_len = len(student_tokens)
    avg_len = len(model_tokens)
    s_counts = Counter(student_tokens)

    score = 0.0
    for term in set(model_tokens):
        tf = s_counts.get(term, 0)
        if tf == 0:
            continue
        # Approximate IDF
        idf = math.log(1.0 + (len(model_tokens) + 1.0) / (model_tokens.count(term) + 0.5))
        numerator = tf * (k1 + 1)
        denominator = tf + k1 * (1 - b + b * (s_len / max(avg_len, 1)))
        score += idf * (numerator / max(denominator, 1e-5))

    # Normalize roughly to [0, 1]
    max_possible = len(set(model_tokens)) * (k1 + 1)
    return min(max(score / max(max_possible, 1.0), 0.0), 1.0)


# ─────────────────────────────────────────────────────────────────────
# Feature Names (22-Dimensional)
# ─────────────────────────────────────────────────────────────────────

FEATURE_NAMES = [
    'tfidf_cosine',           # 1. TF-IDF unigram+bigram cosine
    'char_trigram',           # 2. 3-char n-gram Jaccard (OCR typo tolerant)
    'char_bigram',            # 3. 2-char n-gram Jaccard
    'char_4gram',             # 4. 4-char n-gram Jaccard
    'keyword_coverage',       # 5. Core model keywords matched + synonyms
    'synonym_coverage',       # 6. Fraction of keywords matched via synonyms
    'containment_ratio',      # 7. Model terms contained in student text
    'jaccard_word',           # 8. Exact word Jaccard overlap
    'lemma_overlap',          # 9. Lemmatized token Jaccard overlap
    'bigram_overlap',         # 10. Consecutive 2-word bigram Jaccard
    'trigram_overlap',        # 11. Consecutive 3-word trigram Jaccard
    'lcs_ratio',              # 12. Longest Common Subsequence word ratio
    'rouge_1_f1',             # 13. ROUGE-1 Unigram F1
    'rouge_2_f1',             # 14. ROUGE-2 Bigram F1
    'rouge_l_f1',             # 15. ROUGE-L LCS F1
    'bleu_score',             # 16. Modified BLEU score
    'jaro_winkler_sim',       # 17. Jaro-Winkler string similarity
    'levenshtein_ratio',      # 18. Token-sort Levenshtein ratio
    'bm25_sim',               # 19. BM25 relevance score
    'length_adequacy',        # 20. Logarithmic length adequacy ratio
    'content_density',        # 21. Unique content words / total words
    'negation_match',         # 22. Negation & contradiction alignment
    'fuzzy_keyword_coverage', # 23. OCR-tolerant fuzzy keyword coverage
    'char_wb_tfidf_cosine',   # 24. Word-boundary char n-gram TF-IDF cosine
    'stem_overlap_jaccard',   # 25. Morphological stem Jaccard overlap
    'concept_recall_weighted' # 26. Length-weighted technical concept recall
]


def _light_stem(word: str) -> str:
    """Fast morphological stemmer for OCR/inflection tolerance."""
    w = word.lower()
    for suf in ('ization', 'ational', 'fulness', 'ousness', 'iveness', 'ing', 'tion', 'sion', 'ment', 'ness', 'able', 'ible', 'ity', 'ies', 'ers', 'est', 'ed', 'ly', 'es', 's'):
        if len(w) > len(suf) + 2 and w.endswith(suf):
            return w[:-len(suf)]
    return w


# ─────────────────────────────────────────────────────────────────────
# Core Feature Extraction Engine
# ─────────────────────────────────────────────────────────────────────

def extract_features(model_answer: str, student_answer: str) -> list[float]:
    """
    Extract the full 22-dimensional numerical feature vector.

    Args:
        model_answer   (str): Reference/model answer text
        student_answer (str): Student's answer text

    Returns:
        list[float]: Feature vector of length 22
    """
    ma = _clean(model_answer)
    sa = _clean(student_answer)

    # If student answer is blank, return all zeros
    if not sa.strip():
        return [0.0] * len(FEATURE_NAMES)

    # 1. TF-IDF Cosine
    try:
        vec = TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True)
        tfidf = vec.fit_transform([ma, sa])
        f1 = float(sk_cosine(tfidf[0:1], tfidf[1:2])[0][0])
    except Exception:
        f1 = 0.0

    # 2, 3, 4. Character N-Grams
    f2 = _jaccard(_char_ngrams(ma, 3), _char_ngrams(sa, 3))
    f3 = _jaccard(_char_ngrams(ma, 2), _char_ngrams(sa, 2))
    f4 = _jaccard(_char_ngrams(ma, 4), _char_ngrams(sa, 4))

    # 5, 6. Keyword & Synonym Coverage
    model_kw = set(get_keywords(model_answer))
    student_tokens = set(preprocess(student_answer).split())
    syn_count = 0
    matched_count = 0.0

    if model_kw:
        for kw in model_kw:
            if kw in student_tokens:
                matched_count += 1.0
            else:
                syns = set(get_synonyms(kw))
                if syns & student_tokens:
                    matched_count += 0.92
                    syn_count += 1
        f5 = min(matched_count / len(model_kw), 1.0)
        f6 = min(syn_count / len(model_kw), 1.0)
    else:
        f5 = 1.0
        f6 = 0.0

    # 7. Model Containment Ratio
    ma_lemma_tokens = preprocess(model_answer).split()
    sa_lemma_tokens = preprocess(student_answer).split()
    ma_lemma_set = set(ma_lemma_tokens)
    sa_lemma_set = set(sa_lemma_tokens)

    if ma_lemma_set:
        f7 = len(ma_lemma_set & sa_lemma_set) / len(ma_lemma_set)
    else:
        f7 = 0.0

    # 8, 9. Word & Lemma Jaccard Overlap
    ma_words_list = _words(ma)
    sa_words_list = _words(sa)
    f8 = _jaccard(set(ma_words_list), set(sa_words_list))
    f9 = _jaccard(ma_lemma_set, sa_lemma_set)

    # 10, 11. Bigram & Trigram Overlap
    f10 = _jaccard(set(_ngrams(ma_words_list, 2)), set(_ngrams(sa_words_list, 2)))
    f11 = _jaccard(set(_ngrams(ma_words_list, 3)), set(_ngrams(sa_words_list, 3)))

    # 12. LCS Ratio
    lcs_len = _lcs_length(ma_words_list, sa_words_list)
    denom = len(ma_words_list) + len(sa_words_list)
    f12 = (2.0 * lcs_len) / denom if denom > 0 else 0.0

    # 13, 14, 15. ROUGE-1, ROUGE-2, ROUGE-L
    f13 = _rouge_scores(ma_lemma_tokens, sa_lemma_tokens, n=1)
    f14 = _rouge_scores(ma_lemma_tokens, sa_lemma_tokens, n=2)
    f15 = _rouge_l_score(ma_lemma_tokens, sa_lemma_tokens)

    # 16. Modified BLEU
    f16 = _bleu_score(ma_lemma_tokens, sa_lemma_tokens)

    # 17. Jaro-Winkler
    f17 = _jaro_winkler(ma, sa)

    # 18. Token-Sort Levenshtein Ratio
    f18 = _levenshtein_ratio(ma, sa)

    # 19. BM25 Similarity
    f19 = _bm25_sim(ma_lemma_tokens, sa_lemma_tokens)

    # 20. Length Adequacy (Smooth saturation)
    m_len = max(len(ma_words_list), 1)
    s_len = len(sa_words_list)
    ratio = s_len / m_len
    # Allows slight verbosity without penalty, penalizes extreme shortness smoothly
    f20 = min(1.0, math.sqrt(ratio)) if ratio <= 1.0 else max(0.85, 1.0 - 0.1 * math.log(ratio))

    # 21. Content Density / Type-Token Ratio
    total_words = max(len(sa_words_list), 1)
    f21 = min(len(sa_lemma_set) / total_words, 1.0)

    # 22. Negation Alignment
    f22 = detect_negation_inconsistencies(model_answer, student_answer)

    # 23 & 26. Fuzzy Keyword Coverage & Weighted Technical Concept Recall (OCR-resilient)
    if model_kw:
        fuzzy_hits = 0.0
        weighted_hits = 0.0
        total_weight = 0.0
        sa_long_tokens = [t for t in sa_lemma_set if len(t) >= 3]
        for kw in model_kw:
            w_weight = 1.5 if len(kw) >= 6 else 1.0
            total_weight += w_weight
            if kw in sa_lemma_set:
                fuzzy_hits += 1.0
                weighted_hits += w_weight
            else:
                syns = set(get_synonyms(kw))
                if syns & sa_lemma_set:
                    fuzzy_hits += 0.92
                    weighted_hits += 0.92 * w_weight
                elif len(kw) >= 4 and sa_long_tokens:
                    best_jw = max((_jaro_winkler(kw, st) for st in sa_long_tokens if abs(len(st) - len(kw)) <= 3), default=0.0)
                    if best_jw >= 0.85:
                        fuzzy_hits += 0.88
                        weighted_hits += 0.88 * w_weight
        f23 = min(fuzzy_hits / len(model_kw), 1.0)
        f26 = min(weighted_hits / max(total_weight, 1e-5), 1.0)
    else:
        f23 = 1.0
        f26 = 1.0

    # 24. Character Word-Boundary N-Gram TF-IDF Cosine (highly resilient to OCR noise)
    try:
        cvec = TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5), min_df=1, sublinear_tf=True)
        ctf = cvec.fit_transform([ma, sa])
        f24 = float(sk_cosine(ctf[0:1], ctf[1:2])[0][0])
    except Exception:
        f24 = 0.0

    # 25. Morphological Stem Overlap (Jaccard)
    ma_stems = {_light_stem(w) for w in ma_lemma_tokens if len(w) > 1}
    sa_stems = {_light_stem(w) for w in sa_lemma_tokens if len(w) > 1}
    f25 = _jaccard(ma_stems, sa_stems)

    return [
        round(f, 5) for f in [
            f1, f2, f3, f4, f5, f6, f7, f8, f9, f10,
            f11, f12, f13, f14, f15, f16, f17, f18, f19, f20,
            f21, f22, f23, f24, f25, f26
        ]
    ]
