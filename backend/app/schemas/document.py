from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class InvoiceLineItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    position: int
    description: str
    hsn_sac: str | None = None
    quantity: Decimal | None = None
    unit_price: Decimal | None = None
    tax_rate: Decimal | None = None
    amount: Decimal | None = None


class InvoiceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    check_id: UUID
    document_id: UUID
    invoice_number: str | None = None
    invoice_date: date | None = None
    due_date: date | None = None
    vendor_name: str | None = None
    vendor_gstin: str | None = None
    vendor_address: str | None = None
    buyer_name: str | None = None
    buyer_gstin: str | None = None
    place_of_supply: str | None = None
    currency: str
    subtotal: Decimal | None = None
    cgst_amount: Decimal | None = None
    sgst_amount: Decimal | None = None
    igst_amount: Decimal | None = None
    total_tax: Decimal | None = None
    total: Decimal | None = None
    line_items: list[InvoiceLineItemResponse] = []


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    check_id: UUID
    label: str
    original_filename: str
    mime_type: str
    page_count: int
    extraction_status: str
    extraction_error: str | None = None
    ocr_engine: str
    ocr_confidence: Decimal | None = None
    readability: dict[str, Any] = {}
    fields: dict[str, Any] | None = None
    field_meta: dict[str, Any] = {}
    id_format_valid: bool | None = None
    invoice: InvoiceResponse | None = None
    created_at: datetime
    updated_at: datetime

