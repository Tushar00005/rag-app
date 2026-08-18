"""
Vector similarity calculations.

This module is intentionally isolated from the retrieval/query logic so the
similarity metric can be swapped out or optimized later (e.g. replaced with a
compiled/np.vectorized batch implementation, or migrated to a MySQL stored
function) without touching the retrieval pipeline itself.
"""
from typing import List

import numpy as np


def cosine_similarity(query_vector: List[float], candidate_vector: List[float], candidate_norm: float = None) -> float:
    """
    Computes cosine similarity between a query vector and a candidate vector.
    If `candidate_norm` (precomputed L2 norm) is supplied, it is reused instead
    of being recalculated, which is the main efficiency gain over a naive
    per-row implementation.
    """
    q = np.array(query_vector, dtype=np.float32)
    c = np.array(candidate_vector, dtype=np.float32)

    q_norm = np.linalg.norm(q)
    c_norm = candidate_norm if candidate_norm is not None else np.linalg.norm(c)

    if q_norm == 0 or c_norm == 0:
        return 0.0

    return float(np.dot(q, c) / (q_norm * c_norm))


def batch_cosine_similarity(query_vector: List[float], candidates: List[List[float]], candidate_norms: List[float]) -> List[float]:
    """Vectorized cosine similarity for scoring many candidate chunks at once."""
    q = np.array(query_vector, dtype=np.float32)
    q_norm = np.linalg.norm(q)
    if q_norm == 0 or not candidates:
        return [0.0] * len(candidates)

    matrix = np.array(candidates, dtype=np.float32)
    norms = np.array([n if n else np.linalg.norm(v) for n, v in zip(candidate_norms, candidates)], dtype=np.float32)
    norms[norms == 0] = 1e-10

    scores = matrix @ q / (norms * q_norm)
    return scores.tolist()
