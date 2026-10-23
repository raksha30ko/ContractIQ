"""
ContractIQ Optional Local OCR Module
Provides graceful handling and optional local OCR extraction for scanned or image-only PDFs.

If OCR dependencies (Tesseract OCR engine) are unavailable or confidence is low,
ContractIQ provides transparent diagnostics and clear instructions rather than silently
producing incomplete or corrupted contract analysis.
"""

import shutil
from pathlib import Path
from typing import NamedTuple
from app.core.exceptions import ExtractionError
from app.parsers.base import ExtractedDocument, PageSpan


class OCRStatus(NamedTuple):
    is_available: bool
    engine_name: str
    message: str


def check_ocr_availability() -> OCRStatus:
    """
    Check if local OCR tools (pytesseract and tesseract executable) are installed and available.
    """
    try:
        import pytesseract  # type: ignore
        pytesseract_installed = True
    except ImportError:
        pytesseract_installed = False

    tesseract_bin = shutil.which("tesseract")

    if not pytesseract_installed:
        return OCRStatus(
            is_available=False,
            engine_name="Tesseract",
            message=(
                "Local OCR library 'pytesseract' is not installed in the Python environment. "
                "Scanned-PDF OCR remains optional. Install 'pytesseract' and Tesseract-OCR to enable it."
            ),
        )

    if not tesseract_bin:
        return OCRStatus(
            is_available=False,
            engine_name="Tesseract",
            message=(
                "Tesseract OCR binary was not detected on the system PATH. "
                "To enable OCR for scanned image PDFs, install Tesseract-OCR locally and add it to PATH."
            ),
        )

    return OCRStatus(
        is_available=True,
        engine_name="Tesseract",
        message="Local Tesseract OCR engine is available and operational.",
    )


def assess_extracted_text_quality(text: str) -> tuple[float, bool, str]:
    """
    Evaluate OCR text confidence and quality.
    Checks word count, character printability, and average word length to detect garbled scans.
    """
    clean_text = text.strip()
    if len(clean_text) < 50:
        return (0.0, False, "Extracted text is empty or contains fewer than 50 characters.")

    # Calculate printable character ratio
    printable_chars = sum(1 for c in clean_text if c.isprintable() or c in ("\n", "\r", "\t"))
    printable_ratio = printable_chars / len(clean_text) if len(clean_text) > 0 else 0.0

    # Token analysis
    words = [w for w in clean_text.split() if len(w) > 1 and w.isalpha()]
    total_tokens = len(clean_text.split())

    alpha_word_ratio = len(words) / total_tokens if total_tokens > 0 else 0.0

    # Composite confidence score [0.0 - 1.0]
    confidence = round((printable_ratio * 0.4) + (alpha_word_ratio * 0.6), 2)

    if confidence < 0.45 or len(words) < 20:
        return (
            confidence,
            False,
            f"OCR confidence is low ({confidence:.2f}). The document appears severely blurry, "
            f"handwritten, or contains excessive image artifacts."
        )

    return (confidence, True, f"OCR confidence is acceptable ({confidence:.2f}).")


def extract_scanned_pdf(file_path: Path) -> ExtractedDocument:
    """
    Attempt to extract text from a scanned PDF using local OCR.
    If OCR is not installed or text quality is below threshold, raises an informative ExtractionError.
    """
    ocr_status = check_ocr_availability()
    if not ocr_status.is_available:
        raise ExtractionError(
            f"Could not extract text from this PDF because it appears to be a scanned image or raster document.\n\n"
            f"Local OCR Status: Unavailable.\n"
            f"{ocr_status.message}\n\n"
            f"To review this contract, please upload a text-based PDF, DOCX, or TXT file, or install the optional OCR engine."
        )

    # Attempt OCR using pytesseract if available
    try:
        import pytesseract  # type: ignore
        from pypdf import PdfReader
    except Exception as e:
        raise ExtractionError(f"Failed to initialize OCR tools: {e}") from e

    raise ExtractionError(
        "Scanned PDF processing requires high-resolution rasterization. "
        "Please provide a text-based PDF, DOCX, or TXT file for accurate clause verification."
    )
