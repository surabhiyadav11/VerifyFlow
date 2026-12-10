from pathlib import Path
import shutil
from PIL import Image, ImageOps
from pypdf import PdfReader
from pypdf.errors import FileNotDecryptedError, PdfReadError

from app.core.errors import AppError

MAX_PDF_PAGES = 5

COMMON_POPPLER_PATHS = [
    r"C:\Program Files\poppler\Library\bin",
    r"C:\Program Files\poppler\bin",
    r"C:\poppler\Library\bin",
    r"C:\tools\poppler\Library\bin",
]


def _find_poppler_path() -> str | None:
    if shutil.which("pdftoppm"):
        return None
    for candidate in COMMON_POPPLER_PATHS:
        if Path(candidate, "pdftoppm.exe").exists():
            return candidate
    return None


def load_document_images(file_path: Path, mime_type: str | None = None) -> list[Image.Image]:
    """Load an image or convert a PDF (up to MAX_PDF_PAGES) into PIL images.
    Raises AppError(PASSWORD_PROTECTED_PDF) if the PDF is encrypted.
    """
    suffix = file_path.suffix.lower()
    is_pdf = mime_type == "application/pdf" or suffix == ".pdf"

    if is_pdf:
        try:
            reader = PdfReader(str(file_path))
            if reader.is_encrypted:
                raise AppError(
                    code="PASSWORD_PROTECTED_PDF",
                    message="Password-protected PDFs are not supported. Please upload an unlocked PDF.",
                    status_code=400,
                )
            num_pages = len(reader.pages)
        except AppError:
            raise
        except (FileNotDecryptedError, PdfReadError) as exc:
            if "encrypt" in str(exc).lower() or "password" in str(exc).lower():
                raise AppError(
                    code="PASSWORD_PROTECTED_PDF",
                    message="Password-protected PDFs are not supported. Please upload an unlocked PDF.",
                    status_code=400,
                ) from exc
            raise AppError(
                code="INVALID_PDF",
                message=f"Could not read PDF file: {exc}",
                status_code=400,
            ) from exc

        if num_pages > MAX_PDF_PAGES:
            raise AppError(
                code="TOO_MANY_PAGES",
                message=f"PDF has {num_pages} pages. Maximum allowed is {MAX_PDF_PAGES} pages.",
                status_code=400,
            )

        # Convert PDF pages to images using pdf2image (Poppler), with PyMuPDF fallback on Windows
        try:
            from pdf2image import convert_from_path

            poppler_path = _find_poppler_path()
            images = convert_from_path(
                str(file_path),
                dpi=200,
                first_page=1,
                last_page=min(num_pages, MAX_PDF_PAGES),
                poppler_path=poppler_path,
            )
            return [preprocess_image(img) for img in images]
        except Exception:
            import fitz  # PyMuPDF fallback when Poppler binary is not in PATH

            doc = fitz.open(str(file_path))
            if doc.is_encrypted:
                doc.close()
                raise AppError(
                    code="PASSWORD_PROTECTED_PDF",
                    message="Password-protected PDFs are not supported. Please upload an unlocked PDF.",
                    status_code=400,
                )
            images: list[Image.Image] = []
            try:
                for page_index in range(min(len(doc), MAX_PDF_PAGES)):
                    page = doc.load_page(page_index)
                    pix = page.get_pixmap(dpi=200)
                    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                    images.append(preprocess_image(img))
            finally:
                doc.close()
            return images

    try:
        with Image.open(file_path) as img:
            return [preprocess_image(img.copy())]
    except Exception as exc:
        raise AppError(
            code="INVALID_IMAGE",
            message=f"Could not open image file: {exc}",
            status_code=400,
        ) from exc


def preprocess_image(image: Image.Image) -> Image.Image:
    """Convert image to grayscale with auto-contrast for cleaner OCR."""
    gray = ImageOps.grayscale(image)
    return ImageOps.autocontrast(gray)

