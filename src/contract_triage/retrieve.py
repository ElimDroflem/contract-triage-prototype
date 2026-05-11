"""Retrieval: find similar past redlines from the library.

Given a new clause and a clause_type, return the most similar past
redlines ranked by word overlap (TF-IDF cosine similarity).
"""

import json
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

LIBRARY_PATH = Path(__file__).resolve().parents[2] / "data" / "past_redlines.json"


def load_library():
    """Load the past-redlines library from disk."""
    with open(LIBRARY_PATH) as f:
        return json.load(f)


def find_similar(new_clause_text, clause_type, top_k=3, against="original_text"):
    """Find the top_k library cards most similar to new_clause_text.

    Filters to cards of the same clause_type first, then ranks by
    word overlap. Returns [] if no cards of that type exist.
    """
    library = load_library()
    candidates = [c for c in library if c["clause_type"] == clause_type]
    if not candidates:
        return []

    texts = [c[against] for c in candidates] + [new_clause_text]
    vectorizer = TfidfVectorizer(stop_words="english", lowercase=True)
    vectors = vectorizer.fit_transform(texts)
    scores = cosine_similarity(vectors[-1], vectors[:-1]).flatten()

    ranked = sorted(zip(candidates, scores), key=lambda x: x[1], reverse=True)
    return [{"card": c, "score": float(s)} for c, s in ranked[:top_k]]


if __name__ == "__main__":
    # Smoke test: query three different clause types to prove the retrieval
    # finds the right card for each, even when the wording is different.
    test_cases = [
        ("auto_renewal", "This contract auto-renews for another year unless we cancel with 90 days notice before the end of the term."),
        ("payment_terms", "All invoices must be paid within 30 days of issue."),
        ("governing_law", "This agreement is governed by Delaware law."),
    ]
    for clause_type, clause_text in test_cases:
        results = find_similar(clause_text, clause_type)
        print(f"\n--- {clause_type} ---")
        print(f"Query: {clause_text[:80]}")
        for r in results:
            print(f"  {r['card']['id']}: similarity = {r['score']:.3f}")
