from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.database.db import get_db
from app.logging.audit import log_action
from app.models.chunk import DocumentChunk
from app.models.document import Document, DocumentStatus
from app.models.user import User
from app.schemas.document_schema import DocumentOut, DocumentUploadResponse
from app.services.document_service import process_document, DocumentProcessingError
from app.utils.file_validation import validate_file, FileValidationError

router = APIRouter(prefix="/documents", tags=["Documents"])


def _to_document_out(db: Session, document: Document) -> DocumentOut:
    chunk_count = db.query(func.count(DocumentChunk.id)).filter(DocumentChunk.document_id == document.id).scalar()
    return DocumentOut(
        id=document.id,
        filename=document.filename,
        file_type=document.file_type,
        file_size=document.file_size,
        status=document.status.value if hasattr(document.status, "value") else document.status,
        error_message=document.error_message,
        uploaded_at=document.uploaded_at,
        processed_at=document.processed_at,
        chunk_count=chunk_count or 0,
    )


@router.post("/upload", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    file_bytes = await file.read()

    try:
        ext = validate_file(file, file_bytes)
    except FileValidationError as exc:
        log_action(db, current_user.id, "document_upload", "error", str(exc))
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    document = Document(
        user_id=current_user.id,
        filename=file.filename,
        file_type=ext,
        file_size=len(file_bytes),
        status=DocumentStatus.UPLOADED,
    )

    try:
        db.add(document)
        db.commit()
        db.refresh(document)
    except Exception:
        db.rollback()
        log_action(db, current_user.id, "document_upload", "error", "Database error saving document metadata")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Could not save document. Please try again.")

    try:
        process_document(db, document.id, file_bytes, ext)
        log_action(db, current_user.id, "document_upload", "success", f"document_id={document.id}")
        return DocumentUploadResponse(id=document.id, filename=document.filename, status="completed", message="Document processed successfully.")
    except DocumentProcessingError as exc:
        log_action(db, current_user.id, "document_processing", "error", f"document_id={document.id}: {exc}")
        return DocumentUploadResponse(id=document.id, filename=document.filename, status="failed", message="Document uploaded, but processing failed. See document status for details.")


@router.get("", response_model=list[DocumentOut])
def list_documents(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    documents = (
        db.query(Document)
        .filter(Document.user_id == current_user.id)
        .order_by(Document.uploaded_at.desc())
        .all()
    )
    return [_to_document_out(db, d) for d in documents]


@router.get("/{document_id}", response_model=DocumentOut)
def get_document(document_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    if document.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not have access to this document.")
    return _to_document_out(db, document)


@router.delete("/{document_id}", status_code=status.HTTP_200_OK)
def delete_document(document_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    if document.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not have access to this document.")

    try:
        # Cascade delete removes associated chunks via the ORM relationship/FK.
        db.delete(document)
        db.commit()
        log_action(db, current_user.id, "document_delete", "success", f"document_id={document_id}")
    except Exception:
        db.rollback()
        log_action(db, current_user.id, "document_delete", "error", f"document_id={document_id}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Could not delete document. Please try again.")

    return {"message": "Document deleted successfully."}
