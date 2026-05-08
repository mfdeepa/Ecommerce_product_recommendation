"""
model.py - Core ML logic for Ebuss Product Recommendation System.

Contains:
- load_models(): loads all pickled artefacts into memory cache
- get_recommendations(username): top-20 via User-Based CF (SVD),
  then sentiment-filtered top-5
"""

import os
import pickle
import re

import numpy as np
import pandas as pd
import nltk
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from sklearn.decomposition import TruncatedSVD
from sklearn.metrics.pairwise import cosine_similarity

nltk.download('stopwords', quiet=True)
nltk.download('wordnet', quiet=True)
nltk.download('omw-1.4', quiet=True)

MODELS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'models')

_stop_words = set(stopwords.words('english'))
_lemmatizer = WordNetLemmatizer()

# Contraction map — must be expanded BEFORE punctuation removal.
# Without this "can't" → "cant" (apostrophe stripped), losing the negation signal.
_CONTRACTIONS = {
    "won't": "will not", "can't": "cannot", "don't": "do not",
    "doesn't": "does not", "didn't": "did not", "isn't": "is not",
    "wasn't": "was not", "aren't": "are not", "weren't": "were not",
    "haven't": "have not", "hasn't": "has not", "hadn't": "had not",
    "wouldn't": "would not", "couldn't": "could not", "shouldn't": "should not",
    "i'm": "i am", "i've": "i have", "i'd": "i would", "i'll": "i will",
    "it's": "it is", "that's": "that is", "there's": "there is",
    "they're": "they are", "they've": "they have", "they'll": "they will",
    "we're": "we are", "we've": "we have", "we'll": "we will",
    "you're": "you are", "you've": "you have", "you'll": "you will",
    "he's": "he is", "she's": "she is", "let's": "let us",
}


def _expand_contractions(text: str) -> str:
    for contraction, full_form in _CONTRACTIONS.items():
        text = text.replace(contraction, full_form)
    return text


def preprocess_text(text: str) -> str:
    """Replicate the exact 8-step cleaning pipeline used during training."""
    # Step 1 — type guard
    if not isinstance(text, str):
        return ''
    # Step 2 — lowercase
    text = text.lower()
    # Step 3 — expand contractions (must come before punctuation removal)
    text = _expand_contractions(text)
    # Step 4 — remove URLs
    text = re.sub(r'http\S+|www\S+', '', text)
    # Step 5 — remove HTML tags
    text = re.sub(r'<.*?>', '', text)
    # Step 6 — remove non-alphabetic characters
    text = re.sub(r'[^a-zA-Z\s]', '', text)
    # Step 7 — tokenise
    tokens = text.split()
    # Step 8 — remove stopwords and lemmatise
    tokens = [_lemmatizer.lemmatize(t) for t in tokens
              if t not in _stop_words and len(t) > 2]
    return ' '.join(tokens)


_cache: dict = {}


def load_models():
    """Load all pickled artefacts once and cache them."""
    if _cache:
        return _cache

    def _load(name):
        path = os.path.join(MODELS_DIR, name)
        if not os.path.exists(path):
            raise FileNotFoundError(
                f"Required model file not found: {path}\n"
                "Please run the Jupyter notebook first to generate the model files."
            )
        with open(path, 'rb') as f:
            return pickle.load(f)

    _cache['tfidf']     = _load('tfidf_vectorizer.pkl')
    _cache['sentiment'] = _load('sentiment_model.pkl')
    _cache['matrix']    = _load('user_product_matrix.pkl')
    _cache['ratings']   = pd.read_csv(os.path.join(MODELS_DIR, 'ratings_df.csv'))
    _cache['reviews']   = pd.read_csv(os.path.join(MODELS_DIR, 'clean_data.csv'))
    _cache['reviews']['cleaned_text'] = _cache['reviews']['cleaned_text'].fillna('')
    return _cache


# --------------------------------------------------------------------------- #
#  SVD Latent Factors                                                          #
# --------------------------------------------------------------------------- #

def _get_svd_factors(user_product_matrix: pd.DataFrame,
                     n_components: int = 50) -> tuple:
    """Decompose the user-product matrix once and cache the result. Returns (U, Vt)."""
    if 'svd_U' not in _cache:
        matrix_filled = user_product_matrix.fillna(0).values
        k = min(n_components, min(matrix_filled.shape) - 1)
        svd = TruncatedSVD(n_components=k, random_state=42)
        _cache['svd_U'] = svd.fit_transform(matrix_filled)   # (n_users, k)
        _cache['svd_Vt'] = svd.components_                    # (k, n_items)
    return _cache['svd_U'], _cache['svd_Vt']


# --------------------------------------------------------------------------- #
#  User-Based Collaborative Filtering  (similarity via SVD U vectors)          #
# --------------------------------------------------------------------------- #

def _top20_user_based(username: str, user_product_matrix: pd.DataFrame,
                      n: int = 20, n_similar: int = 50) -> list:
    """
    Top-N products using User-Based CF with SVD.
    Neighbours are found by comparing SVD user-latent vectors (U) instead of
    raw ratings, so users with the same taste profile are clustered even if
    they haven't rated the exact same products.
    Predicted scores use the original rating values of those neighbours.
    """
    if username not in user_product_matrix.index:
        return []

    U, _ = _get_svd_factors(user_product_matrix)
    user_idx = user_product_matrix.index.get_loc(username)

    # Find neighbours in SVD latent space
    sims = cosine_similarity(U[user_idx].reshape(1, -1), U)[0]
    sim_series = pd.Series(sims, index=user_product_matrix.index).drop(username)
    top_similar = sim_series.nlargest(n_similar)

    already_rated = set(user_product_matrix.loc[username].dropna().index)

    sim_sum = top_similar.abs().sum()
    if sim_sum == 0:
        return []

    matrix_filled = user_product_matrix.fillna(0)
    predicted = matrix_filled.loc[top_similar.index].T.dot(top_similar) / sim_sum
    predicted = predicted.drop(list(already_rated), errors='ignore')
    return predicted.nlargest(n).index.tolist()


# --------------------------------------------------------------------------- #
#  Sentiment Filter                                                            #
# --------------------------------------------------------------------------- #

def _wilson_lower_bound(positive: int, total: int, z: float = 1.96) -> float:
    """
    Wilson score lower bound — industry-standard confidence-adjusted positive rate.

    Why: raw positive_pct treats 1/1 (100%) the same as 250/265 (94%). Wilson
    penalises products with few reviews by widening the confidence interval —
    a product with 1 review gets ~34% Wilson score while one with 265 mostly-
    positive reviews gets ~90%+. This prevents low-review products from
    dominating the top-5 simply because all 1–3 of their reviews were positive.

    z=1.96 → 95% confidence interval.
    Returns a score in [0, 100].
    """
    if total == 0:
        return 0.0
    p = positive / total
    denom  = 1 + z * z / total
    centre = p + z * z / (2 * total)
    spread = z * ((p * (1 - p) + z * z / (4 * total)) / total) ** 0.5
    return round(((centre - spread) / denom) * 100, 2)


def _sentiment_filter(products: list, reviews_df: pd.DataFrame,
                      tfidf, sentiment_model, top_k: int = 5) -> list:
    """
    For each product:
      1. Fetch all its reviews from reviews_df.
      2. Transform with TF-IDF vectorizer.
      3. Predict binary sentiment: 1=Positive, 0=Negative via predict().
      4. Compute raw positive_pct and Wilson lower bound score.
    Rank by Wilson score (not raw %) to avoid products with very few reviews
    dominating the top-5 with trivial 100% scores.
    Return top_k products.
    """
    scores = []
    for product in products:
        product_reviews = reviews_df[
            reviews_df['product_name'] == product
        ]['cleaned_text']

        if len(product_reviews) == 0:
            scores.append({
                'product'              : product,
                'total_reviews'        : 0,
                'positive_reviews'     : 0,
                'negative_reviews'     : 0,
                'positive_sentiment_pct': 0.0,
                'wilson_score'         : 0.0,
            })
            continue

        features       = tfidf.transform(product_reviews)
        predictions    = sentiment_model.predict(features)
        total          = len(predictions)
        positive_count = int((predictions == 1).sum())
        negative_count = total - positive_count
        pos_pct        = round((positive_count / total) * 100, 2)
        wilson         = _wilson_lower_bound(positive_count, total)

        scores.append({
            'product'              : product,
            'total_reviews'        : total,
            'positive_reviews'     : positive_count,
            'negative_reviews'     : negative_count,
            'positive_sentiment_pct': pos_pct,
            'wilson_score'         : wilson,
        })

    # Rank by Wilson lower bound — penalises products with few reviews
    scores.sort(key=lambda x: x['wilson_score'], reverse=True)
    return scores[:top_k]


# --------------------------------------------------------------------------- #
#  Public API                                                                  #
# --------------------------------------------------------------------------- #

def get_best_engine() -> tuple:
    """Return the recommendation engine type and display label."""
    return 'user', 'User-Based CF'


def get_recommendations(username: str):
    """
    Public API called by app.py.

    Pipeline: User-Based CF top-20 -> sentiment filter -> top-5.

    Returns:
        (True,  list_of_5_dicts)  on success
        (False, error_message)    on failure
    """
    try:
        models = load_models()
    except FileNotFoundError as e:
        return False, str(e)

    if username not in models['ratings']['user_name'].values:
        return False, f"User '{username}' not found. Please enter a valid username."

    top20 = _top20_user_based(username, models['matrix'], n=20, n_similar=50)

    if not top20:
        return False, "Not enough data to generate recommendations for this user."

    top5 = _sentiment_filter(
        top20,
        models['reviews'],
        models['tfidf'],
        models['sentiment'],
        top_k=5
    )
    return True, top5


def username_exists(username: str) -> bool:
    """Return True if username is present in the ratings data."""
    try:
        models = load_models()
        return username in models['ratings']['user_name'].values
    except FileNotFoundError:
        return False


def get_all_users() -> list:
    """Return sorted list of all known usernames (for the autocomplete / dropdown)."""
    try:
        models = load_models()
        return sorted(models['ratings']['user_name'].unique().tolist())
    except FileNotFoundError:
        return []
