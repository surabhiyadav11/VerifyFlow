from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.check import CheckStatus, DocType, OverallStatus
from app.schemas.document import DocumentResponse


class CheckCreateRequest(BaseModel):
    doc_type: DocType


class CheckResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    doc_type: DocType
    status: CheckStatus
    overall_status: OverallStatus | None = None
    report_stale: bool
    validated_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    documents: list[DocumentResponse] = []

