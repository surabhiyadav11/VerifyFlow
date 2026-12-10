"""Test script for M1c: run OCR + local regex redaction + Gemini invoice extraction on a file."""

import json
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.extraction.invoice import extract_invoice_fields
from app.services.imaging.preprocess import load_document_images
from app.services.ocr.tesseract import TesseractOCRProvider
from app.services.storage.temp_files import temporary_upload_file


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python scripts/test_extract.py <path-to-file>")
        sys.exit(1)

    source_path = Path(sys.argv[1]).resolve()
    if not source_path.exists():
        print(f"Error: File not found: {source_path}")
        sys.exit(1)

    raw_bytes = source_path.read_bytes()
    ocr_provider = TesseractOCRProvider()

    with temporary_upload_file(raw_bytes, suffix=source_path.suffix) as temp_path:
        images = load_document_images(temp_path)
        ocr_result = ocr_provider.extract_from_images(images)

    extracted, redaction = extract_invoice_fields(ocr_result.text)
    output = {
        "ocr_engine": ocr_result.engine,
        "ocr_confidence": ocr_result.mean_confidence,
        "redacted_ids": {
            "pans": redaction.pans,
            "aadhaars": redaction.aadhaars,
        },
        "extracted_invoice": json.loads(extracted.model_dump_json()),
    }
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()

