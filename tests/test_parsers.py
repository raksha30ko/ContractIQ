from pathlib import Path
import pytest
from app.core.exceptions import ExtractionError, FileValidationError
from app.parsers import parse_document
from app.parsers.validator import validate_file_upload


SAMPLE_DIR = Path(__file__).resolve().parent.parent / "sample_contracts"


def test_txt_parser():
    txt_path = SAMPLE_DIR / "sample_residential_lease.txt"
    assert txt_path.exists()
    doc = parse_document(txt_path, "txt")
    assert doc.file_type == "txt"
    assert doc.page_count >= 1
    assert "RESIDENTIAL LEASE AGREEMENT" in doc.raw_text
    assert "Jordan Miller" in doc.raw_text


def test_docx_parser():
    docx_path = SAMPLE_DIR / "sample_residential_lease.docx"
    assert docx_path.exists()
    doc = parse_document(docx_path, "docx")
    assert doc.file_type == "docx"
    assert doc.page_count >= 1
    assert "RESIDENTIAL LEASE AGREEMENT" in doc.raw_text
    assert "Apex Heights Residential" in doc.raw_text


def test_pdf_parser():
    pdf_path = SAMPLE_DIR / "sample_residential_lease.pdf"
    assert pdf_path.exists()
    doc = parse_document(pdf_path, "pdf")
    assert doc.file_type == "pdf"
    assert doc.page_count == 3
    assert "RESIDENTIAL LEASE AGREEMENT" in doc.raw_text
    assert "Late fee" in doc.raw_text or "LATE CHARGES" in doc.raw_text


def test_empty_file_validation(tmp_path):
    empty_file = tmp_path / "empty.txt"
    empty_file.write_text("")
    with pytest.raises(FileValidationError, match="completely empty"):
        validate_file_upload(empty_file, "empty.txt")


def test_unsupported_extension(tmp_path):
    invalid_file = tmp_path / "test.exe"
    invalid_file.write_text("dummy binary content")
    with pytest.raises(FileValidationError, match="Unsupported file format"):
        validate_file_upload(invalid_file, "test.exe")


def test_mismatched_magic_bytes(tmp_path):
    fake_pdf = tmp_path / "fake.pdf"
    fake_pdf.write_text("This is plain text, not a PDF")
    with pytest.raises(FileValidationError, match="does not match"):
        validate_file_upload(fake_pdf, "fake.pdf")
