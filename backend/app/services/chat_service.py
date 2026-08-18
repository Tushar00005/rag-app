"""
Orchestrates the question-answering flow: embed the question, retrieve
relevant chunks from MySQL, call the LLM for a grounded answer, and build
the source citation list.
"""
import json
from typing import List, Tuple

from sqlalchemy.orm import Session

from app.rag.embeddings import embed_query, EmbeddingError
from app.rag.retrieval import retrieve_relevant_chunks, RetrievalError, RetrievedChunk
from app.services.llm_service import generate_grounded_answer, LLMServiceError, NOT_FOUND_PHRASE


class ChatServiceError(Exception):
    pass


def answer_question(db: Session, user_id: int, question: str) -> Tuple[str, List[RetrievedChunk]]:
    try:
        query_vector = embed_query(question)
    except EmbeddingError as exc:
        raise ChatServiceError(f"Could not process your question: {exc}") from exc

    try:
        chunks = retrieve_relevant_chunks(db, user_id=user_id, query_embedding=query_vector)
    except RetrievalError as exc:
        raise ChatServiceError(f"Could not search your documents: {exc}") from exc

    if not chunks:
        return NOT_FOUND_PHRASE, []

    try:
        answer = generate_grounded_answer(question, chunks)
    except LLMServiceError as exc:
        raise ChatServiceError(f"Could not generate an answer: {exc}") from exc

    return answer, chunks


def serialize_sources(chunks: List[RetrievedChunk]) -> str:
    return json.dumps(
        [
            {
                "document_id": c.document_id,
                "filename": c.filename,
                "page_number": c.page_number,
                "chunk_id": c.chunk_id,
                "similarity_score": c.score,
            }
            for c in chunks
        ]
    )
