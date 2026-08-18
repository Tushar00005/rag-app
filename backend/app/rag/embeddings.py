"""
Embedding generation using Sentence Transformers.

The model is loaded once per process (module-level singleton) since loading
it is relatively expensive. Embeddings are returned as plain Python lists of
floats so they can be JSON-serialized directly into a MySQL TEXT/JSON column.
"""
from functools import lru_cache
from typing import List

import numpy as np

from app.config.settings import get_settings

settings = get_settings()


class EmbeddingError(Exception):
    pass


@lru_cache()
def _get_model():
    # Imported lazily so the rest of the app can start even if the (large)
    # sentence-transformers dependency is still downloading its model weights.
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(settings.EMBEDDING_MODEL_NAME)


def embed_texts(texts: List[str]) -> List[List[float]]:
    if not texts:
        return []
    try:
        model = _get_model()
        vectors = model.encode(texts, convert_to_numpy=True, normalize_embeddings=False, show_progress_bar=False)
        return [v.astype(float).tolist() for v in vectors]
    except Exception as exc:
        raise EmbeddingError(f"Failed to generate embeddings: {exc}") from exc


def embed_query(text: str) -> List[float]:
    return embed_texts([text])[0]


def vector_norm(vector: List[float]) -> float:
    return float(np.linalg.norm(np.array(vector, dtype=np.float32)))
