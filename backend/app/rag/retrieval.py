"""
Retrieval pipeline implemented directly on top of MySQL — no vector database.

Strategy:
1. Pull candidate chunks (with their stored embeddings) for the user's
   documents from MySQL via SQLAlchemy.
2. Deserialize the JSON-encoded embedding column back into float vectors.
3. Score every candidate against the query embedding using the `similarity`
   module (batched cosine similarity).
4. Sort and return the top-K chunks.

For a personal knowledge base (hundreds to low-thousands of chunks per user)
pulling all candidate rows and scoring them in-process is fast and simple.
The function is written so the candidate-fetching step can later be swapped
for a pre-filtered MySQL query (e.g. restricting by document_id, date range,
or an approximate keyword pre-filter) without changing the scoring logic.
"""
import json
from dataclasses import dataclass
from typing import List, Optional

from sqlalchemy.orm import Session

from app.config.settings import get_settings
from app.models.chunk import DocumentChunk
from app.models.document import Document, DocumentStatus
from app.rag.similarity import batch_cosine_similarity

settings = get_settings()


@dataclass
class RetrievedChunk:
    chunk_id: int
    document_id: int
    filename: str
    content: str
    page_number: Optional[int]
    score: float


class RetrievalError(Exception):
    pass


def retrieve_relevant_chunks(
    db: Session,
    user_id: int,
    query_embedding: List[float],
    top_k: int = None,
    document_ids: Optional[List[int]] = None,
) -> List[RetrievedChunk]:
    top_k = top_k or settings.TOP_K_CHUNKS

    try:
        query = (
            db.query(DocumentChunk, Document.filename, Document.id)
            .join(Document, DocumentChunk.document_id == Document.id)
            .filter(Document.user_id == user_id)
            .filter(Document.status == DocumentStatus.COMPLETED)
            .filter(DocumentChunk.embedding.isnot(None))
        )

        if document_ids:
            query = query.filter(Document.id.in_(document_ids))

        rows = query.all()
        if not rows:
            return []

        candidate_vectors = []
        candidate_norms = []
        metadata = []

        for chunk, filename, document_id in rows:
            try:
                vector = json.loads(chunk.embedding)
            except (TypeError, ValueError):
                continue
            candidate_vectors.append(vector)
            candidate_norms.append(chunk.embedding_norm or 0.0)
            metadata.append((chunk.id, document_id, filename, chunk.content, chunk.page_number))

        if not candidate_vectors:
            return []

        scores = batch_cosine_similarity(query_embedding, candidate_vectors, candidate_norms)

        ranked = sorted(zip(metadata, scores), key=lambda x: x[1], reverse=True)
        top = ranked[:top_k]

        return [
            RetrievedChunk(
                chunk_id=meta[0],
                document_id=meta[1],
                filename=meta[2],
                content=meta[3],
                page_number=meta[4],
                score=round(float(score), 4),
            )
            for meta, score in top
        ]
    except Exception as exc:
        raise RetrievalError(f"Failed to retrieve relevant chunks: {exc}") from exc
