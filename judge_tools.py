# /// script
# requires-python = ">=3.10"
# dependencies = ["sentence-transformers", "rapidfuzz"]
# ///
"""Numeric judge tools: character distance and semantic similarity.

levenshtein_sim(a, b) = 1 - distance / max(len)
cosine_sim(a, b)      = dot product of normalized multilingual embeddings
cosine_dist           = 1 - cosine_sim

CLI: uv run judge_tools.py FILE_A FILE_B  -> JSON
"""
import json
import sys
from functools import lru_cache

from rapidfuzz.distance import Levenshtein

MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"


@lru_cache(maxsize=1)
def _model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(MODEL_NAME)


def levenshtein_sim(a, b):
    if not a and not b:
        return 1.0
    return 1 - Levenshtein.distance(a, b) / max(len(a), len(b))


def cosine_sim(a, b):
    ea, eb = _model().encode([a, b], normalize_embeddings=True)
    return float(ea @ eb)


def metrics(a, b):
    cos = cosine_sim(a, b)
    return {
        "levenshtein_sim": round(levenshtein_sim(a, b), 4),
        "cosine_sim": round(cos, 4),
        "cosine_dist": round(1 - cos, 4),
    }


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: uv run judge_tools.py FILE_A FILE_B")
    texts = []
    for path in sys.argv[1:]:
        with open(path, encoding="utf-8") as f:
            texts.append(f.read().strip())
    print(json.dumps(metrics(*texts)))


if __name__ == "__main__":
    main()
