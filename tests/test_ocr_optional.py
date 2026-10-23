import pytest
from pathlib import Path
from app.core.exceptions import ExtractionError
from app.parsers.ocr_module import (
    assess_extracted_text_quality,
    check_ocr_availability,
    extract_scanned_pdf,
)
from app.parsers.pdf_parser import PDFParser


def test_check_ocr_availability():
    status = check_ocr_availability()
    # On systems without tesseract, is_available will be False with a helpful guidance message
    assert isinstance(status.is_available, bool)
    assert status.engine_name == "Tesseract"
    assert len(status.message) > 10


def test_assess_text_quality():
    # 1. Clean, readable text
    good_text = (
        "This residential lease agreement is entered into on July 1, 2026. "
        "Tenant agrees to pay monthly rent of $1,500 due on the first day of each month. "
        "Security deposit shall be returned within 30 days after vacating."
    )
    conf_good, ok_good, msg_good = assess_extracted_text_quality(good_text)
    assert ok_good is True
    assert conf_good > 0.70

    # 2. Severely garbled / empty scan text
    bad_text = "### %%% @@@ 1234 ???? __----"
    conf_bad, ok_bad, msg_bad = assess_extracted_text_quality(bad_text)
    assert ok_bad is False
    assert conf_bad < 0.45


def test_scanned_pdf_informative_error_message(tmp_path: Path):
    dummy_pdf = tmp_path / "dummy_scanned.pdf"
    dummy_pdf.write_bytes(b"%PDF-1.4 empty pdf dummy")

    # Should raise ExtractionError explaining OCR status rather than crashing silently
    with pytest.raises(ExtractionError) as exc_info:
        extract_scanned_pdf(dummy_pdf)

    err_str = str(exc_info.value)
    assert "scanned" in err_str.lower() or "ocr" in err_str.lower()
    assert "tesseract" in err_str.lower() or "text-based" in err_str.lower()
