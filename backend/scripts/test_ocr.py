"""Test script for M1b: run OCR on a local PDF or image file using temporary_upload_file."""

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.imaging.preprocess import load_document_images
from app.services.ocr.tesseract import TesseractOCRProvider
from app.services.storage.temp_files import temporary_upload_file


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python scripts/test_ocr.py <path-to-file>")
        sys.exit(1)

    source_path = Path(sys.argv[1]).resolve()
    if not source_path.exists():
        print(f"Error: File not found: {source_path}")
        sys.exit(1)

    raw_bytes = source_path.read_bytes()
    provider = TesseractOCRProvider()

    with temporary_upload_file(raw_bytes, suffix=source_path.suffix) as temp_path:
        images = load_document_images(temp_path)
        result = provider.extract_from_images(images)
        temp_ref = temp_path

    print(f"Pages processed : {len(images)}")
    print(f"OCR Engine      : {result.engine}")
    print(f"Mean Confidence : {result.mean_confidence}%")
    print(f"Temp file deleted: {not temp_ref.exists()}")
    print("-" * 60)
    print(result.text)


if __name__ == "__main__":
    main()

