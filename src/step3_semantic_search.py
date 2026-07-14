"""
step3_semantic_search.py
--------------------------
PURPOSE (BONUS: "Implement semantic search over clauses using embeddings")

This lets you type a plain-English question like:

    "Which contracts let a party walk away with only 30 days notice?"

...and get back the contracts whose clauses are the closest MEANING
match, even if they don't use the exact same words as your question.

HOW IT WORKS (in plain English)
---------------------------------
1. We take every clause extracted in Step 2 (termination, confidentiality,
   liability -- 3 clauses per contract) and turn each one into a list of
   numbers called an "embedding" or "vector". Similar-meaning text ends
   up with similar numbers.
2. We turn your typed question into a vector the same way.
3. We measure how close your question's vector is to every clause's
   vector (using "cosine similarity" -- a standard way to measure how
   similar two vectors are), and return the closest matches.

We use scikit-learn's TF-IDF vectorizer to build these vectors. This is
a lightweight, fully-offline form of embedding search (no extra model
download, no extra API cost) that is standard in real-world search
systems and easy to explain in an interview: "we represent each clause
as a vector, then rank by cosine similarity."

(NOTE: if you want to try heavier, more powerful neural embeddings
instead -- e.g. the `sentence-transformers` library, or the OpenAI /
Voyage embeddings APIs -- you would only need to change the
`build_vectors()` function below. Everything else in this file stays
the same. This is left as a documented extension rather than the
default, so the project stays fast and dependency-light to run.)

HOW TO RUN THIS FILE
---------------------
    python src/step3_semantic_search.py "party can end the contract with short notice"

Or run it with no argument for an interactive prompt:

    python src/step3_semantic_search.py
"""

import argparse
import os
import sys

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

sys.path.append(os.path.dirname(__file__))
from utils import load_json


CLAUSE_TYPES = ["termination_clause", "confidentiality_clause", "liability_clause"]


def build_clause_index(results: list) -> list:
    """
    Flatten the results (which have 3 clauses per contract) into one
    list where each item is a single clause, tagged with which contract
    and which clause type it came from. This is what we'll search over.
    """
    index = []
    for row in results:
        for clause_type in CLAUSE_TYPES:
            clause_text = row.get(clause_type, "")
            if clause_text and clause_text != "Not found in contract":
                index.append(
                    {
                        "contract_id": row["contract_id"],
                        "clause_type": clause_type,
                        "text": clause_text,
                    }
                )
    return index


def build_vectors(texts: list):
    """
    Turn a list of text strings into TF-IDF vectors.

    TF-IDF ("Term Frequency - Inverse Document Frequency") gives higher
    weight to words that are distinctive to a particular clause and
    lower weight to very common words ("the", "agreement", "shall")
    that appear everywhere and don't help distinguish one clause from
    another.
    """
    vectorizer = TfidfVectorizer(stop_words="english")
    vectors = vectorizer.fit_transform(texts)
    return vectorizer, vectors


def search(query: str, clause_index: list, vectorizer, clause_vectors, top_k: int = 5):
    """
    Compare the query's vector against every clause's vector and return
    the top_k most similar clauses, sorted from most to least similar.
    """
    query_vector = vectorizer.transform([query])
    similarities = cosine_similarity(query_vector, clause_vectors)[0]

    # Pair each clause with its similarity score, then sort high-to-low.
    scored = list(zip(clause_index, similarities))
    scored.sort(key=lambda pair: pair[1], reverse=True)

    return scored[:top_k]


def print_results(scored_results):
    if not scored_results or scored_results[0][1] == 0:
        print("No good matches found. Try different wording.")
        return

    for rank, (clause, score) in enumerate(scored_results, start=1):
        print(f"\n#{rank}  (similarity: {score:.3f})")
        print(f"Contract: {clause['contract_id']}")
        print(f"Clause type: {clause['clause_type']}")
        print(f"Text: {clause['text']}")


def main():
    parser = argparse.ArgumentParser(
        description="Bonus: semantic search over extracted contract clauses."
    )
    parser.add_argument(
        "query",
        nargs="?",
        default=None,
        help="Your search question. If omitted, you'll be asked to type one.",
    )
    parser.add_argument(
        "--results_file",
        default="output/results.json",
        help="Output of Step 2 (default: output/results.json)",
    )
    parser.add_argument(
        "--top_k", type=int, default=5, help="How many matches to show (default: 5)"
    )
    args = parser.parse_args()

    if not os.path.exists(args.results_file):
        raise FileNotFoundError(
            f"Could not find '{args.results_file}'. Did you run Step 2 first? "
            f"Try: python src/step2_analyze_contracts.py"
        )

    results = load_json(args.results_file)
    clause_index = build_clause_index(results)

    if not clause_index:
        print("No clauses available to search over. Run Step 2 first.")
        return

    texts = [item["text"] for item in clause_index]
    vectorizer, clause_vectors = build_vectors(texts)

    query = args.query
    if not query:
        query = input("Type a question about the contracts: ").strip()

    scored_results = search(query, clause_index, vectorizer, clause_vectors, top_k=args.top_k)
    print_results(scored_results)


if __name__ == "__main__":
    main()
