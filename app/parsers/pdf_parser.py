from pathlib import Path
from pypdf import PdfReader
from app.core.exceptions import ExtractionError
from app.parsers.base import DocumentParser, ExtractedDocument, PageSpan


class PDFParser(DocumentParser):
    """Extracts text from text-based PDF documents page by page."""

    def parse(self, file_path: Path) -> ExtractedDocument:
        try:
            reader = PdfReader(str(file_path))
        except Exception as e:
            raise ExtractionError(f"Failed to open PDF document: {e}") from e

        pages_spans: list[PageSpan] = []
        full_text_parts: list[str] = []
        current_char = 0

        total_pages = len(reader.pages)
        if total_pages == 0:
            raise ExtractionError("PDF document has no pages.")

        for idx, page in enumerate(reader.pages, start=1):
            try:
                page_text = page.extract_text() or ""
            except Exception as e:
                page_text = ""

            page_len = len(page_text)
            pages_spans.append(
                PageSpan(
                    page_number=idx,
                    text=page_text,
                    char_start=current_char,
                    char_end=current_char + page_len,
                )
            )
            full_text_parts.append(page_text)
            current_char += page_len + 1  # accounting for join separator

        full_text = "\n".join(full_text_parts)

        # Check if text is essentially empty (scanned image PDF)
        if len(full_text.strip()) < 30:
            from app.parsers.ocr_module import extract_scanned_pdf
            return extract_scanned_pdf(file_path)

        return ExtractedDocument(
            raw_text=full_text,
            file_type="pdf",
            page_count=total_pages,
            pages=pages_spans,
        )
