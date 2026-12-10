from decimal import Decimal
from pathlib import Path
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models.check import Check, CheckStatus, DocType
from app.models.document import Document, DocumentLabel, ExtractionStatus
from app.models.invoice import Invoice, InvoiceLineItem
from app.services.extraction.invoice import extract_invoice_fields
from app.services.imaging.preprocess import load_document_images
from app.services.ocr.tesseract import TesseractOCRProvider
from app.services.storage.temp_files import temporary_upload_file


def process_invoice_document_upload(
    *,
    db: Session,
    check: Check,
    filename: str,
    mime_type: str,
    file_bytes: bytes,
) -> Document:
    """Save temp file -> convert PDF/image -> run Tesseract OCR -> regex redact IDs ->
    extract fields via Gemini -> delete temp file -> persist Document, Invoice, InvoiceLineItem.
    """
    suffix = Path(filename).suffix.lower() or (".pdf" if mime_type == "application/pdf" else ".png")
    ocr_provider = TesseractOCRProvider()

    with temporary_upload_file(file_bytes, suffix=suffix) as temp_path:
        images = load_document_images(temp_path, mime_type=mime_type)
        page_count = len(images)
        first_w, first_h = images[0].size if images else (0, 0)
        ocr_result = ocr_provider.extract_from_images(images)

    # Temp file is now guaranteed deleted outside the with block.
    document = Document(
        check_id=check.id,
        label=DocumentLabel.invoice,
        original_filename=filename,
        mime_type=mime_type,
        page_count=page_count,
        extraction_status=ExtractionStatus.pending,
        ocr_engine=ocr_result.engine,
        ocr_confidence=Decimal(str(ocr_result.mean_confidence)),
        readability={
            "width": first_w,
            "height": first_h,
            "readable": first_w >= 500 and first_h >= 500,
        },
        fields=None,  # DESIGN.md: documents.fields is NULL for invoices
        field_meta={},
    )
    db.add(document)
    db.flush()

    try:
        extracted, _redaction = extract_invoice_fields(ocr_result.text)
    except AppError as exc:
        document.extraction_status = ExtractionStatus.failed
        document.extraction_error = exc.message
        db.commit()
        db.refresh(document)
        raise
    except Exception as exc:
        document.extraction_status = ExtractionStatus.failed
        document.extraction_error = str(exc)
        db.commit()
        db.refresh(document)
        raise AppError(
            code="EXTRACTION_FAILED",
            message=f"Failed to extract invoice fields: {exc}",
            status_code=502,
        ) from exc

    # Build per-field metadata
    conf_val = float(ocr_result.mean_confidence)
    field_names = [
        "invoice_number",
        "invoice_date",
        "due_date",
        "vendor_name",
        "vendor_gstin",
        "vendor_address",
        "buyer_name",
        "buyer_gstin",
        "place_of_supply",
        "subtotal",
        "cgst_amount",
        "sgst_amount",
        "igst_amount",
        "total_tax",
        "total",
        "currency",
    ]
    document.field_meta = {
        name: {"confidence": conf_val, "edited": False, "source": "llm"}
        for name in field_names
    }
    document.extraction_status = ExtractionStatus.done

    invoice = Invoice(
        check_id=check.id,
        document_id=document.id,
        invoice_number=extracted.invoice_number,
        invoice_date=extracted.invoice_date,
        due_date=extracted.due_date,
        vendor_name=extracted.vendor_name,
        vendor_gstin=extracted.vendor_gstin,
        vendor_address=extracted.vendor_address,
        buyer_name=extracted.buyer_name,
        buyer_gstin=extracted.buyer_gstin,
        place_of_supply=extracted.place_of_supply,
        currency=extracted.currency,
        subtotal=extracted.subtotal,
        cgst_amount=extracted.cgst_amount,
        sgst_amount=extracted.sgst_amount,
        igst_amount=extracted.igst_amount,
        total_tax=extracted.total_tax,
        total=extracted.total,
    )
    db.add(invoice)
    db.flush()

    for idx, item in enumerate(extracted.line_items):
        line_item = InvoiceLineItem(
            invoice_id=invoice.id,
            position=idx + 1,
            description=item.description or "",
            hsn_sac=item.hsn_sac,
            quantity=item.quantity,
            unit_price=item.unit_price,
            tax_rate=item.tax_rate,
            amount=item.amount,
        )
        db.add(line_item)

    if check.doc_type == DocType.invoice:
        check.status = CheckStatus.extracted

    db.commit()
    db.refresh(document)
    return document

