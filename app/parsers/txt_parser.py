from pathlib import Path
from app.core.exceptions import ExtractionError
from app.parsers.base import DocumentParser, ExtractedDocument, PageSpan


class TXTParser(DocumentParser):
    """Extracts text from plain text (.txt) files."""

    def parse(self, file_path: Path) -> ExtractedDocument:
        raw_text = ""
        encodings = ["utf-8", "utf-8-sig", "latin-1", "cp1252"]
        success = False

        for enc in encodings:
            try:
                with open(file_path, "r", encoding=enc) as f:
                    raw_text = f.read()
                success = True
                break
            except (UnicodeDecodeError, OSError):
                continue

        if not success:
            raise ExtractionError("Failed to decode text file. Ensure it is saved in a standard text encoding (e.g. UTF-8).")

        raw_text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
        if not raw_text.strip():
            raise ExtractionError("The uploaded text document is completely empty.")

        # Estimate virtual pages (~2000 chars per page)
        chars_per_page = 2000
        pages_spans: list[PageSpan] = []
        total_len = len(raw_text)
        page_num = 1
        pos = 0

        while pos < total_len:
            next_pos = min(pos + chars_per_page, total_len)
            if next_pos < total_len:
                newline_pos = raw_text.rfind("\n", pos, next_pos)
                if newline_pos > pos + 500:
                    next_pos = newline_pos + 1

            page_slice = raw_text[pos:next_pos]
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
            raw_text=raw_text,
            file_type="txt",
            page_count=len(pages_spans),
            pages=pages_spans,
        )
