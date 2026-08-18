"""
Orchestrates the document ingestion pipeline:
extract text -> clean -> chunk -> embed -> persist chunks in MySQL -> update status.
"""
import json

from sqlalchemy.orm import Session

from app.models.document import Document, DocumentStatus
from app.models.chunk import DocumentChunk
from app.rag.chunking import chunk_pages
from app.rag.embeddings import embed_texts, vector_norm, EmbeddingError
from app.utils.text_extraction import extract_text, TextExtractionError
from datetime import datetime, timezone


class DocumentProcessingError(Exception):
    pass


def process_document(db: Session, document_id: int, file_bytes: bytes, file_ext: str) -> None:
    """
    Runs the full pipeline for a single document and updates its status in MySQL.
    Any failure along the way marks the document as FAILED with an error message
    rather than raising past this point, so the caller (API layer) can respond
    cleanly to the client.
    """
    document = db.query(Document).filter(Document.id == document_id).first()
    if document is None:
        raise DocumentProcessingError("Document not found")

    try:
        document.status = DocumentStatus.PROCESSING
        db.commit()

        pages = extract_text(file_bytes, file_ext)
        chunks = chunk_pages(pages)

        if not chunks:
            raise DocumentProcessingError("No meaningful text chunks could be produced from this document.")

        texts = [c.content for c in chunks]
        vectors = embed_texts(texts)

        chunk_rows = []
        for idx, (chunk, vector) in enumerate(zip(chunks, vectors)):
            chunk_rows.append(
                DocumentChunk(
                    document_id=document.id,
                    chunk_index=idx,
                    content=chunk.content,
                    page_number=chunk.page_number,
                    embedding=json.dumps(vector),
                    embedding_norm=vector_norm(vector),
                )
            )

        db.bulk_save_objects(chunk_rows)

        document.status = DocumentStatus.COMPLETED
        document.processed_at = datetime.now(timezone.utc)
        document.error_message = None
        db.commit()

    except (TextExtractionError, EmbeddingError, DocumentProcessingError) as exc:
        db.rollback()
        document.status = DocumentStatus.FAILED
        document.error_message = str(exc)
        db.commit()
        raise DocumentProcessingError(str(exc)) from exc
    except Exception as exc:
        db.rollback()
        document.status = DocumentStatus.FAILED
        document.error_message = "An unexpected error occurred while processing this document."
        db.commit()
        raise DocumentProcessingError(str(exc)) from exc
