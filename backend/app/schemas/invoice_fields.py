from datetime import date
from decimal import Decimal, InvalidOperation
import re
from typing import Any

from pydantic import BaseModel, Field, field_validator

from app.utils.dates import parse_indian_date


def _parse_decimal(value: Any) -> Decimal | None:
    if value is None or value == "":
        return None
    if isinstance(value, Decimal):
        return value
    if isinstance(value, (int, float)):
        return Decimal(str(value))
    cleaned = re.sub(r"[^\d.\-]", "", str(value).replace(",", ""))
    if not cleaned or cleaned in {"-", ".", "-."}:
        return None
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return None


class InvoiceLineItemSchema(BaseModel):
    description: str = ""
    hsn_sac: str | None = None
    quantity: Decimal | None = None
    unit_price: Decimal | None = None
    tax_rate: Decimal | None = None
    amount: Decimal | None = None

    @field_validator("quantity", "unit_price", "tax_rate", "amount", mode="before")
    @classmethod
    def validate_decimals(cls, v: Any) -> Decimal | None:
        return _parse_decimal(v)


class InvoiceExtractionSchema(BaseModel):
    invoice_number: str | None = None
    invoice_date: date | None = None
    due_date: date | None = None
    vendor_name: str | None = None
    vendor_gstin: str | None = None
    vendor_address: str | None = None
    buyer_name: str | None = None
    buyer_gstin: str | None = None
    place_of_supply: str | None = None
    line_items: list[InvoiceLineItemSchema] = Field(default_factory=list)
    subtotal: Decimal | None = None
    cgst_amount: Decimal | None = None
    sgst_amount: Decimal | None = None
    igst_amount: Decimal | None = None
    total_tax: Decimal | None = None
    total: Decimal | None = None
    currency: str = "INR"

    @field_validator("invoice_date", "due_date", mode="before")
    @classmethod
    def validate_dates(cls, v: Any) -> date | None:
        return parse_indian_date(v)

    @field_validator(
        "subtotal",
        "cgst_amount",
        "sgst_amount",
        "igst_amount",
        "total_tax",
        "total",
        mode="before",
    )
    @classmethod
    def validate_money(cls, v: Any) -> Decimal | None:
        return _parse_decimal(v)

    @field_validator("invoice_number", "vendor_gstin", "buyer_gstin", mode="before")
    @classmethod
    def normalise_upper(cls, v: Any) -> str | None:
        if v is None:
            return None
        s = str(v).strip().upper()
        return s or None

    @field_validator("currency", mode="before")
    @classmethod
    def normalise_currency(cls, v: Any) -> str:
        if not v:
            return "INR"
        return str(v).strip().upper() or "INR"

