from pathlib import Path
import docx
from app.core.exceptions import ExtractionError
from app.parsers.base import DocumentParser, ExtractedDocument, PageSpan


class DOCXParser(DocumentParser):
    """Extracts text from Microsoft Word (.docx) files."""

    def parse(self, file_path: Path) -> ExtractedDocument:
        try:
            doc = docx.Document(str(file_path))
        except Exception as e:
            raise ExtractionError(f"Failed to open DOCX file: {e}") from e

        paragraph_texts: list[str] = []
        for p in doc.paragraphs:
            text = p.text.strip()
            if text:
                paragraph_texts.append(text)

        # Also extract table text if any
        for table in doc.tables:
            for row in table.rows:
                row_cells = [c.text.strip() for c in row.cells if c.text.strip()]
                if row_cells:
                    paragraph_texts.append(" | ".join(row_cells))

        if not paragraph_texts:
            raise ExtractionError("The DOCX document is empty or contains no readable text paragraphs.")

        full_text = "\n\n".join(paragraph_texts)

        # Approximate virtual pages (~2000 chars per page for DOCX without fixed layout engine)
        chars_per_page = 2000
        pages_spans: list[PageSpan] = []
        total_len = len(full_text)
        page_num = 1
        pos = 0

        while pos < total_len:
            next_pos = min(pos + chars_per_page, total_len)
            # Try to break at a newline if possible
            if next_pos < total_len:
                newline_pos = full_text.rfind("\n", pos, next_pos)
                if newline_pos > pos + 500:
                    next_pos = newline_pos + 1

            page_slice = full_text[pos:next_pos]
            pages_spans.append(
                PageSpan(
                    page_number=page_num,
                    text=page_slice,
                    char_start=pos,
                    char_end=next_pos,
                )
            )
            pos = next_pos
            page_num += 1

        return ExtractedDocument(
            raw_text=full_text,
            file_type="docx",
            page_count=len(pages_spans),
            pages=pages_spans,
        )
