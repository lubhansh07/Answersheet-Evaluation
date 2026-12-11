"""
feature_extractor.py
--------------------
TF-IDF Feature Extraction Module
Converts text into numerical TF-IDF vectors for similarity comparison.
"""

from sklearn.feature_extraction.text import TfidfVectorizer


def get_tfidf_vectors(text1: str, text2: str):
    """
    Compute TF-IDF vectors for two preprocessed text documents.
    
    Args:
        text1 (str): Preprocessed model answer text
        text2 (str): Preprocessed student answer text
    
    Returns:
        tuple: (vector1, vector2) as sparse matrices
    """
    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),   # unigrams + bigrams for richer features
        min_df=1,
        sublinear_tf=True     # apply log normalization to TF
    )

    corpus = [text1, text2]
    tfidf_matrix = vectorizer.fit_transform(corpus)

    return tfidf_matrix[0], tfidf_matrix[1], vectorizer


def get_feature_names(vectorizer) -> list:
    """
    Return all feature names (terms) from a fitted TF-IDF vectorizer.
    
    Args:
        vectorizer: Fitted TfidfVectorizer instance
    
    Returns:
        list: Feature names
    """
    return vectorizer.get_feature_names_out().tolist()
