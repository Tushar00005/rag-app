from typing import List

from pydantic import BaseModel

from app.schemas.document_schema import DocumentOut


class DashboardStats(BaseModel):
    total_documents: int
    processed_documents: int
    processing_documents: int
    failed_documents: int
    total_chunks: int
    recent_uploads: List[DocumentOut]
