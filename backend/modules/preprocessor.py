"""
preprocessor.py
---------------
Advanced NLP Text Preprocessing & Semantic Synset Module.
Handles:
  1. Contraction expansion (don't -> do not, etc.)
  2. Cleaning & tokenization
  3. Stop-word removal with domain-preservation
  4. Lemmatization & POS-tagging
  5. WordNet Synonym extraction for semantic matching
"""

import re
import nltk
try:
    from nltk.tokenize import word_tokenize
except Exception:
    word_tokenize = lambda t: t.split()

# Try loading stopwords and lemmatizer safely without blocking network requests
try:
    from nltk.corpus import stopwords
    base_stop_words = set(stopwords.words('english'))
except Exception:
    base_stop_words = {
        'i', 'me', 'my', 'myself', 'we', 'our', 'ours', 'ourselves', 'you', 'your', 'yours',
        'yourself', 'yourselves', 'he', 'him', 'his', 'himself', 'she', 'her', 'hers',
        'herself', 'it', 'its', 'itself', 'they', 'them', 'their', 'theirs', 'themselves',
        'what', 'which', 'who', 'whom', 'this', 'that', 'these', 'those', 'am', 'is', 'are',
        'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'having', 'do', 'does',
        'did', 'doing', 'a', 'an', 'the', 'and', 'but', 'if', 'or', 'because', 'as', 'until',
        'while', 'of', 'at', 'by', 'for', 'with', 'about', 'against', 'between', 'into',
        'through', 'during', 'before', 'after', 'above', 'below', 'to', 'from', 'up', 'down',
        'in', 'out', 'on', 'off', 'over', 'under', 'again', 'further', 'then', 'once', 'here',
        'there', 'when', 'where', 'why', 'how', 'any', 'such', 'only', 'own', 'same', 'so',
        'than', 'too', 'very', 's', 't', 'can', 'will', 'just', 'should', 'now'
    }

# Words that change meaning significantly in technical answers (preserve them)
PRESERVED_WORDS = {'not', 'no', 'nor', 'all', 'both', 'each', 'few', 'more', 'most', 'other', 'some', 'such'}
STOP_WORDS = base_stop_words - PRESERVED_WORDS

_lemmatizer = None
def _get_lemmatizer():
    global _lemmatizer
    if _lemmatizer is None:
        try:
            from nltk.stem import WordNetLemmatizer
            _lemmatizer = WordNetLemmatizer()
        except Exception:
            _lemmatizer = False
    return _lemmatizer

import functools

_wordnet_corpus = None
def _get_wordnet():
    global _wordnet_corpus
    if _wordnet_corpus is None:
        try:
            from nltk.corpus import wordnet
            # Quick check
            wordnet.synsets('test')
            _wordnet_corpus = wordnet
        except Exception:
            _wordnet_corpus = False
    return _wordnet_corpus


@functools.lru_cache(maxsize=8192)
def safe_lemmatize(word: str) -> str:
    lem = _get_lemmatizer()
    if lem and hasattr(lem, 'lemmatize'):
        try:
            return lem.lemmatize(word)
        except Exception:
            pass
    # Fallback rule-based morphological normalization
    w = word.lower()
    if w.endswith('ies') and len(w) > 4:
        return w[:-3] + 'y'
    if w.endswith('es') and len(w) > 3 and not w.endswith('ses'):
        return w[:-2]
    if w.endswith('s') and not w.endswith('ss') and len(w) > 3:
        return w[:-1]
    if w.endswith('ing') and len(w) > 5:
        return w[:-3]
    if w.endswith('ed') and len(w) > 4:
        return w[:-2]
    return w

# Common English Contractions
CONTRACTIONS = {
    r"won\'t": "will not",
    r"can\'t": "cannot",
    r"n\'t": " not",
    r"\'re": " are",
    r"\'s": " is",
    r"\'d": " would",
    r"\'ll": " will",
    r"\'t": " not",
    r"\'ve": " have",
    r"\'m": " am",
}


def expand_contractions(text: str) -> str:
    """Expand contractions like don't -> do not."""
    for pattern, replacement in CONTRACTIONS.items():
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
    return text


# Common academic and technical synonyms cache for instant and reliable matching
ACADEMIC_SYNONYMS = {
    'fast': {'rapid', 'quick', 'speedy', 'high-speed'},
    'big': {'large', 'huge', 'massive', 'vast'},
    'small': {'compact', 'little', 'tiny', 'minor'},
    'method': {'approach', 'technique', 'procedure', 'process', 'manner', 'way', 'strategy'},
    'use': {'utilize', 'apply', 'employ', 'leverage', 'adopt'},
    'create': {'generate', 'produce', 'build', 'construct', 'develop', 'design', 'make'},
    'show': {'demonstrate', 'illustrate', 'indicate', 'display', 'exhibit', 'reveal'},
    'require': {'demand', 'need', 'necessitate', 'stipulate'},
    'predict': {'forecast', 'estimate', 'infer', 'project', 'calculate'},
    'store': {'save', 'persist', 'retain', 'archive', 'hold'},
    'retrieve': {'fetch', 'access', 'read', 'get', 'extract', 'obtain'},
    'allow': {'enable', 'permit', 'facilitate', 'support'},
    'divide': {'split', 'partition', 'segment', 'separate'},
    'combine': {'merge', 'fuse', 'integrate', 'unite', 'join'},
    'modify': {'alter', 'change', 'adjust', 'update', 'transform'},
    'secure': {'safe', 'protected', 'encrypted', 'authenticated'},
    'error': {'bug', 'fault', 'defect', 'flaw', 'mistake', 'exception'},
    'main': {'primary', 'chief', 'principal', 'key', 'major', 'essential'},
    'function': {'feature', 'capability', 'purpose', 'role', 'operation'},
    'concept': {'principle', 'idea', 'notion', 'theory', 'paradigm'},
    'accurate': {'correct', 'precise', 'exact', 'valid'},
    'improve': {'enhance', 'boost', 'optimize', 'refine', 'upgrade'},
    'convert': {'transform', 'translate', 'encode', 'map'},
}

@functools.lru_cache(maxsize=16384)
def _get_synonyms_tuple(word: str) -> tuple:
    w = word.lower().strip()
    synonyms = {w}
    if w in ACADEMIC_SYNONYMS:
        synonyms.update(ACADEMIC_SYNONYMS[w])
    wn = _get_wordnet()
    if wn:
        try:
            for syn in wn.synsets(w):
                for lemma in syn.lemmas():
                    name = lemma.name().replace('_', ' ').lower()
                    if len(name.split()) == 1 and name.isalpha():
                        synonyms.add(name)
        except Exception:
            pass
    return tuple(synonyms)


def get_synonyms(word: str) -> set:
    """
    Retrieve synonyms for a given word using cached WordNet synsets and academic lookup.
    """
    return set(_get_synonyms_tuple(word))


@functools.lru_cache(maxsize=4096)
def preprocess(text: str) -> str:
    """
    Full NLP preprocessing pipeline with caching for fast repeated scoring.
    1. Expand contractions
    2. Lowercase
    3. Remove special characters (preserving alphanumerics)
    4. Tokenize
    5. Remove stop words
    6. Lemmatization (safe)
    """
    if not text or not isinstance(text, str):
        return ""

    # 1. Expand contractions
    text = expand_contractions(text)

    # 2. Lowercase
    text = text.lower()

    # 3. Clean special characters
    text = re.sub(r'[^a-z0-9\s]', ' ', text)

    # 4. Tokenize
    try:
        tokens = word_tokenize(text)
    except Exception:
        tokens = text.split()

    # 5. Filter stop words & short noise tokens
    tokens = [t for t in tokens if t not in STOP_WORDS and len(t) > 1]

    # 6. Lemmatize
    lemmatized = [safe_lemmatize(t) for t in tokens]

    return ' '.join(lemmatized)


@functools.lru_cache(maxsize=4096)
def _get_keywords_tuple(text: str) -> tuple:
    processed = preprocess(text)
    if not processed:
        return ()
    return tuple(sorted(set(processed.split())))


def get_keywords(text: str) -> list:
    """
    Extract unique meaningful keywords from text after preprocessing.
    """
    return list(_get_keywords_tuple(text))



def get_token_count(text: str) -> int:
    """
    Return total meaningful token count of raw text.
    """
    if not text:
        return 0
    try:
        tokens = word_tokenize(text.lower())
    except Exception:
        tokens = text.lower().split()
    return len([t for t in tokens if t.isalpha()])
