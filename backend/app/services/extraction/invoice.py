from decimal import Decimal

from app.schemas.invoice_fields import InvoiceExtractionSchema
from app.services.llm.base import LLMProvider
from app.services.llm.gemini import GeminiLLMProvider
from app.services.llm.prompts.invoice import INVOICE_EXTRACTION_PROMPT
from app.utils.redaction import RedactionResult, extract_and_redact_ids


def extract_invoice_fields(
    ocr_text: str,
    llm_provider: LLMProvider | None = None,
) -> tuple[InvoiceExtractionSchema, RedactionResult]:
    """Redact standalone PAN/Aadhaar numbers from the OCR text using local regex,
    send the redacted OCR text to Gemini, and validate with InvoiceExtractionSchema.
    """
    redaction = extract_and_redact_ids(ocr_text)
    provider = llm_provider or GeminiLLMProvider()
    raw_dict = provider.extract_fields(redaction.redacted_text, INVOICE_EXTRACTION_PROMPT)
    extracted = InvoiceExtractionSchema.model_validate(raw_dict)

    # Derive total_tax if missing and component taxes are present
    if extracted.total_tax is None:
        components = [
            amt
            for amt in (extracted.cgst_amount, extracted.sgst_amount, extracted.igst_amount)
            if amt is not None
        ]
        if components:
            extracted.total_tax = sum(components, Decimal("0.00"))

    return extracted, redaction

