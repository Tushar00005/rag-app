from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.database.db import get_db
from app.models.chunk import DocumentChunk
from app.models.document import Document, DocumentStatus
from app.models.user import User
from app.routers.documents_router import _to_document_out
from app.schemas.dashboard_schema import DashboardStats

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/stats", response_model=DashboardStats)
def get_dashboard_stats(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    base_query = db.query(Document).filter(Document.user_id == current_user.id)

    total_documents = base_query.count()
    processed_documents = base_query.filter(Document.status == DocumentStatus.COMPLETED).count()
    processing_documents = base_query.filter(Document.status == DocumentStatus.PROCESSING).count()
    failed_documents = base_query.filter(Document.status == DocumentStatus.FAILED).count()

    total_chunks = (
        db.query(func.count(DocumentChunk.id))
        .join(Document, DocumentChunk.document_id == Document.id)
        .filter(Document.user_id == current_user.id)
        .scalar()
    ) or 0

    recent = base_query.order_by(Document.uploaded_at.desc()).limit(5).all()

    return DashboardStats(
        total_documents=total_documents,
        processed_documents=processed_documents,
        processing_documents=processing_documents,
        failed_documents=failed_documents,
        total_chunks=total_chunks,
        recent_uploads=[_to_document_out(db, d) for d in recent],
    )
