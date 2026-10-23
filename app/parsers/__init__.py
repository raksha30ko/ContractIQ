from pathlib import Path
from app.core.exceptions import FileValidationError
from app.parsers.base import DocumentParser, ExtractedDocument
from app.parsers.docx_parser import DOCXParser
from app.parsers.pdf_parser import PDFParser
from app.parsers.txt_parser import TXTParser


def get_parser(extension: str) -> DocumentParser:
    """Return the appropriate parser for the given file extension."""
    ext = extension.lower().lstrip(".")
    if ext == "pdf":
        return PDFParser()
    elif ext == "docx":
        return DOCXParser()
    elif ext == "txt":
        return TXTParser()
    else:
        raise FileValidationError(f"No parser available for file extension: .{ext}")


def parse_document(file_path: Path, extension: str) -> ExtractedDocument:
    """Parse document using appropriate parser."""
    parser = get_parser(extension)
    return parser.parse(file_path)
