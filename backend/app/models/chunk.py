from sqlalchemy import Column, Integer, ForeignKey, Text, DateTime, Float, func, Index
from sqlalchemy.orm import relationship

from app.database.db import Base


class DocumentChunk(Base):
    """
    Stores a chunk of extracted document text plus its embedding vector.

    The embedding is persisted as a JSON-encoded list of floats in a TEXT/JSON
    column so that similarity search can be implemented purely with MySQL +
    application-level vector math, without any dedicated vector database.
    `embedding_norm` caches the L2 norm of the vector so cosine similarity at
    query time only needs a dot product, avoiding recomputation per row.
    """

    __tablename__ = "document_chunks"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    page_number = Column(Integer, nullable=True)
    embedding = Column(Text, nullable=True)  # JSON-encoded float array
    embedding_norm = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    document = relationship("Document", back_populates="chunks")

    __table_args__ = (
        Index("ix_chunks_document_index", "document_id", "chunk_index"),
    )
