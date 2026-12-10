from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db.session import get_db
from app.models.check import Check, DocType
from app.models.document import Document, DocumentLabel
from app.schemas.document import DocumentResponse
from app.services.pipeline import process_invoice_document_upload

router = APIRouter(prefix="/checks/{check_id}/documents", tags=["documents"])

ALLOWED_MIME_TYPES = {
    "application/pdf",
    "image/jpeg",
    "image/png",
}
EXTENSION_TO_MIME = {
    ".pdf": "application/pdf",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
}
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB
MAX_INVOICE_FILES_PER_CHECK = 10


@router.post("", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    check_id: UUID,
    file: UploadFile = File(...),
    label: DocumentLabel = Form(default=DocumentLabel.invoice),
    db: Session = Depends(get_db),
) -> Document:
    check = db.query(Check).filter(Check.id == check_id).first()
    if not check:
        raise AppError(
            code="CHECK_NOT_FOUND",
            message=f"Check {check_id} was not found.",
            status_code=404,
        )

    filename = file.filename or "document"
    ext = Path(filename).suffix.lower()
    content_type = (file.content_type or "").lower()
    if content_type in {"image/jpg"}:
        content_type = "image/jpeg"
    if content_type not in ALLOWED_MIME_TYPES:
        content_type = EXTENSION_TO_MIME.get(ext, "")

    if content_type not in ALLOWED_MIME_TYPES or ext not in EXTENSION_TO_MIME:
        raise AppError(
            code="UNSUPPORTED_FILE_TYPE",
            message="Only PDF, JPG and PNG files are allowed.",
            status_code=400,
        )

    file_bytes = await file.read()
    if not file_bytes:
        raise AppError(
            code="EMPTY_FILE",
            message="Uploaded file is empty.",
            status_code=400,
        )
    if len(file_bytes) > MAX_FILE_SIZE_BYTES:
        raise AppError(
            code="FILE_TOO_LARGE",
            message="File size exceeds the 10 MB limit.",
            status_code=400,
        )

    if check.doc_type == DocType.invoice:
        existing_count = db.query(Document).filter(Document.check_id == check.id).count()
        if existing_count >= MAX_INVOICE_FILES_PER_CHECK:
            raise AppError(
                code="TOO_MANY_FILES",
                message=f"An invoice check can have at most {MAX_INVOICE_FILES_PER_CHECK} files.",
                status_code=400,
            )
        return process_invoice_document_upload(
            db=db,
            check=check,
            filename=filename,
            mime_type=content_type,
            file_bytes=file_bytes,
        )

    raise AppError(
        code="KYC_NOT_IMPLEMENTED",
        message="KYC extraction is scheduled for Milestone M4.",
        status_code=501,
    )

