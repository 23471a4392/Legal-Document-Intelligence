import io
import logging
import os
import shutil
from dataclasses import dataclass
from typing import List

import fitz  # PyMuPDF
from PIL import Image
import pytesseract

from app.core.config import settings

logger = logging.getLogger("legallens.pdf")


class PDFProcessingError(Exception):
    def __init__(self, message: str, code: str = "PDF_ERROR"):
        super().__init__(message)
        self.message = message
        self.code = code


@dataclass
class ExtractedPDFResult:
    page_count: int
    pages: List[dict]  # [{"page": 1, "text": "..."}]
    full_text: str
    is_ocr: bool


def _configure_tesseract() -> bool:
    """Locate Tesseract binary if installed on Windows or PATH."""
    if settings.TESSERACT_CMD and os.path.isfile(settings.TESSERACT_CMD):
        pytesseract.pytesseract.tesseract_cmd = settings.TESSERACT_CMD
        return True

    found = shutil.which("tesseract")
    if found:
        pytesseract.pytesseract.tesseract_cmd = found
        return True

    common_windows_paths = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe"),
    ]
    for path in common_windows_paths:
        if os.path.isfile(path):
            pytesseract.pytesseract.tesseract_cmd = path
            return True
    return False


def validate_and_extract_pdf(file_bytes: bytes, filename: str = "document.pdf") -> ExtractedPDFResult:
    if not file_bytes or len(file_bytes) == 0:
        raise PDFProcessingError("The uploaded file is empty (0 bytes).", code="EMPTY_FILE")

    if not file_bytes.lstrip()[:5].startswith(b"%PDF-"):
        raise PDFProcessingError(
            f"'{filename}' is not a valid PDF file (missing PDF header signature).",
            code="UNSUPPORTED_FILE",
        )

    try:
        doc = fitz.open(stream=file_bytes, filetype="pdf")
    except Exception as exc:
        logger.warning("Corrupted PDF '%s': %s", filename, exc)
        raise PDFProcessingError(
            f"'{filename}' appears to be corrupted or unreadable as a PDF.",
            code="CORRUPTED_PDF",
        )

    try:
        if doc.is_encrypted:
            raise PDFProcessingError(
                f"'{filename}' is password-protected. Please unlock or decrypt the PDF before uploading.",
                code="PASSWORD_PROTECTED",
            )

        page_count = len(doc)
        if page_count == 0:
            raise PDFProcessingError(
                f"'{filename}' contains zero pages.",
                code="EMPTY_PDF",
            )

        pages: List[dict] = []
        total_chars = 0

        for idx in range(page_count):
            page = doc.load_page(idx)
            text = (page.get_text("text") or "").strip()
            total_chars += len(text)
            pages.append({"page": idx + 1, "text": text})

        is_ocr = False
        # If text extraction yielded almost nothing, treat as scanned PDF and run OCR
        if total_chars < 30:
            if not _configure_tesseract():
                raise PDFProcessingError(
                    f"'{filename}' appears to be a scanned PDF with no embedded text, and Tesseract OCR is not installed on this server. "
                    "Install Tesseract OCR (https://github.com/UB-Mannheim/tesseract/wiki) or upload a text-based PDF.",
                    code="OCR_UNAVAILABLE",
                )

            is_ocr = True
            pages = []
            total_ocr_chars = 0
            for idx in range(page_count):
                page = doc.load_page(idx)
                pix = page.get_pixmap(dpi=200)
                img = Image.open(io.BytesIO(pix.tobytes("png")))
                ocr_text = (pytesseract.image_to_string(img) or "").strip()
                total_ocr_chars += len(ocr_text)
                pages.append({"page": idx + 1, "text": ocr_text})

            if total_ocr_chars < 15:
                raise PDFProcessingError(
                    f"OCR completed on '{filename}' but no readable text could be extracted.",
                    code="EMPTY_EXTRACTED_TEXT",
                )

        full_text = "\n\n".join(
            f"--- PAGE {p['page']} ---\n{p['text']}" for p in pages if p["text"]
        )

        return ExtractedPDFResult(
            page_count=page_count,
            pages=pages,
            full_text=full_text,
            is_ocr=is_ocr,
        )
    finally:
        doc.close()
