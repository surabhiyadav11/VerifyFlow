from pathlib import Path
import shutil
from PIL import Image
import pytesseract
from pytesseract import Output

from app.services.ocr.base import OCRProvider, OCRResult, OCRWord

COMMON_TESSERACT_PATHS = [
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    str(Path.home() / r"AppData\Local\Programs\Tesseract-OCR\tesseract.exe"),
]


def _configure_tesseract_cmd() -> None:
    if shutil.which("tesseract"):
        return
    for candidate in COMMON_TESSERACT_PATHS:
        if Path(candidate).exists():
            pytesseract.pytesseract.tesseract_cmd = candidate
            return


class TesseractOCRProvider(OCRProvider):
    def __init__(self) -> None:
        _configure_tesseract_cmd()

    def extract_text(self, image: Image.Image) -> OCRResult:
        _configure_tesseract_cmd()
        data = pytesseract.image_to_data(image, output_type=Output.DICT)
        words: list[OCRWord] = []
        n_boxes = len(data.get("text", []))

        for i in range(n_boxes):
            raw_text = (data["text"][i] or "").strip()
            if not raw_text:
                continue
            try:
                conf = float(data["conf"][i])
            except (ValueError, TypeError):
                conf = -1.0
            if conf < 0:
                continue

            x = int(data["left"][i])
            y = int(data["top"][i])
            w = int(data["width"][i])
            h = int(data["height"][i])
            words.append(
                OCRWord(
                    text=raw_text,
                    confidence=conf,
                    bbox=(x, y, x + w, y + h),
                )
            )

        full_text = pytesseract.image_to_string(image).strip()
        mean_conf = (
            round(sum(w.confidence for w in words) / len(words), 2) if words else 0.0
        )
        return OCRResult(
            text=full_text,
            words=words,
            mean_confidence=mean_conf,
            engine="tesseract-5",
        )

