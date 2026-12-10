from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session, joinedload

from app.core.errors import AppError
from app.db.session import get_db
from app.models.check import Check, CheckStatus
from app.models.document import Document
from app.models.invoice import Invoice
from app.schemas.check import CheckCreateRequest, CheckResponse

router = APIRouter(prefix="/checks", tags=["checks"])


@router.post("", response_model=CheckResponse, status_code=status.HTTP_201_CREATED)
def create_check(payload: CheckCreateRequest, db: Session = Depends(get_db)) -> Check:
    check = Check(
        doc_type=payload.doc_type,
        status=CheckStatus.draft,
        report_stale=False,
    )
    db.add(check)
    db.commit()
    db.refresh(check)
    return check


@router.get("/{check_id}", response_model=CheckResponse)
def get_check(check_id: UUID, db: Session = Depends(get_db)) -> Check:
    check = (
        db.query(Check)
        .options(
            joinedload(Check.documents)
            .joinedload(Document.invoice)
            .joinedload(Invoice.line_items)
        )
        .filter(Check.id == check_id)
        .first()
    )
    if not check:
        raise AppError(
            code="CHECK_NOT_FOUND",
            message=f"Check {check_id} was not found.",
            status_code=404,
        )
    return check

