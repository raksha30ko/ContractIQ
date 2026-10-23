import re
from app.engine.models import Clause
from app.parsers.base import ExtractedDocument, PageSpan


SECTION_HEADER_PATTERNS = [
    # E.g. "SECTION 4. EARLY TERMINATION" or "Article 3: Late Fees"
    re.compile(
        r"(?:\n|^)\s*(?P<label>SECTION|Section|ARTICLE|Article|CLAUSE|Clause|PARAGRAPH|Paragraph)\s+"
        r"(?P<number>[0-9A-Za-z\.\-]+)\s*[:\.\-]?\s*(?P<title>[^\n]+)?",
        re.MULTILINE,
    ),
    # E.g. "4. PAYMENT AND RENT" or "12. SECURITY DEPOSIT"
    re.compile(
        r"(?:\n|^)\s*(?P<number>\d{1,2}\.|\([a-z0-9]\))\s+(?P<title>[A-Z][A-Za-z0-9\s,\-]{2,50})(?=\n|$)",
        re.MULTILINE,
    ),
    # E.g. "TERMINATION OF LEASE" in all caps on its own line
    re.compile(
        r"(?:\n|^)\s*(?P<title>[A-Z0-9\s\-\/]{4,50})(?=\n\s*[A-Z0-9a-z])",
        re.MULTILINE,
    ),
]


def find_page_for_offset(offset: int, pages: list[PageSpan]) -> int:
    """Find the 1-based page number corresponding to a character offset in the document."""
    if not pages:
        return 1
    for page in pages:
        if page.char_start <= offset <= page.char_end:
            return page.page_number
    # Fallback to last page if offset is at the very end
    return pages[-1].page_number if pages else 1


def segment_document(doc: ExtractedDocument) -> list[Clause]:
    """
    Segment the extracted document text into individual clauses with section titles
    and page number tracking.
    """
    text = doc.raw_text
    if not text.strip():
        return []

    # Find candidate split boundaries
    split_indices: list[tuple[int, str]] = []  # (char_index, section_title)

    for pattern in SECTION_HEADER_PATTERNS:
        for match in pattern.finditer(text):
            start = match.start()
            # Extract clean title if available
            groups = match.groupdict()
            title = ""
            if "title" in groups and groups["title"]:
                title = groups["title"].strip()
            elif "label" in groups and "number" in groups:
                title = f"{groups['label']} {groups['number']}"
            elif "number" in groups:
                title = f"Section {groups['number'].strip('.')}"

            # Only add if not duplicate or too close to an existing boundary (< 40 chars)
            if not any(abs(start - existing[0]) < 40 for existing in split_indices):
                split_indices.append((start, title))

    # Sort boundaries in document order
    split_indices.sort(key=lambda x: x[0])

    # If too few boundaries found via headers, fall back to double-newline paragraphs
    if len(split_indices) < 2:
        split_indices = []
        for m in re.finditer(r"\n\s*\n", text):
            pos = m.end()
            if not any(abs(pos - existing[0]) < 50 for existing in split_indices):
                split_indices.append((pos, ""))

    # Ensure document start is included
    if not split_indices or split_indices[0][0] > 0:
        split_indices.insert(0, (0, "Preamble / Recitals"))

    clauses: list[Clause] = []
    total_len = len(text)

    for i in range(len(split_indices)):
        start_idx, title = split_indices[i]
        end_idx = split_indices[i + 1][0] if i + 1 < len(split_indices) else total_len

        clause_text = text[start_idx:end_idx].strip()
        # Skip trivial or empty whitespace segments
        if len(clause_text) < 15:
            continue

        page_num = find_page_for_offset(start_idx, doc.pages)
        clause_id = f"clause-{len(clauses) + 1:03d}"

        # If title wasn't set from header, try to take the first non-empty line as title
        clean_title = title
        if not clean_title:
            first_line = clause_text.split("\n")[0].strip()[:60]
            clean_title = first_line if len(first_line) > 3 else f"Clause {len(clauses) + 1}"

        clauses.append(
            Clause(
                clause_id=clause_id,
                index=len(clauses) + 1,
                text=clause_text,
                page_number=page_num,
                section_title=clean_title,
                char_start=start_idx,
                char_end=end_idx,
            )
        )

    # If segmentation resulted in 0 clauses, treat whole text as 1 clause
    if not clauses and text.strip():
        clauses.append(
            Clause(
                clause_id="clause-001",
                index=1,
                text=text.strip(),
                page_number=1,
                section_title="Full Agreement",
                char_start=0,
                char_end=len(text),
            )
        )

    return clauses


def split_clause_at(clauses: list[Clause], target_clause_id: str, split_char_pos: int) -> list[Clause]:
    """
    Split a specific clause into two clauses at `split_char_pos` relative to clause text.
    """
    new_clauses: list[Clause] = []
    idx = 1
    for c in clauses:
        if c.clause_id == target_clause_id:
            text_len = len(c.text)
            if 10 < split_char_pos < text_len - 10:
                first_text = c.text[:split_char_pos].strip()
                second_text = c.text[split_char_pos:].strip()

                first_clause = Clause(
                    clause_id=f"clause-{idx:03d}",
                    index=idx,
                    text=first_text,
                    page_number=c.page_number,
                    section_title=f"{c.section_title} (Part 1)",
                    char_start=c.char_start,
                    char_end=c.char_start + split_char_pos,
                )
                idx += 1
                new_clauses.append(first_clause)

                second_clause = Clause(
                    clause_id=f"clause-{idx:03d}",
                    index=idx,
                    text=second_text,
                    page_number=c.page_number,
                    section_title=f"{c.section_title} (Part 2)",
                    char_start=c.char_start + split_char_pos,
                    char_end=c.char_end,
                )
                idx += 1
                new_clauses.append(second_clause)
                continue
        # Otherwise keep as is, just renumbering index
        c_copy = c.model_copy()
        c_copy.index = idx
        c_copy.clause_id = f"clause-{idx:03d}"
        idx += 1
        new_clauses.append(c_copy)

    return new_clauses


def merge_adjacent_clauses(clauses: list[Clause], clause_id_1: str, clause_id_2: str) -> list[Clause]:
    """
    Merge two adjacent clauses into a single clause.
    """
    # Find indices
    pos1 = -1
    pos2 = -1
    for i, c in enumerate(clauses):
        if c.clause_id == clause_id_1:
            pos1 = i
        elif c.clause_id == clause_id_2:
            pos2 = i

    if pos1 == -1 or pos2 == -1 or abs(pos1 - pos2) != 1:
        # Not adjacent or not found, return unchanged
        return clauses

    first_idx = min(pos1, pos2)
    second_idx = max(pos1, pos2)
    c1 = clauses[first_idx]
    c2 = clauses[second_idx]

    merged_text = f"{c1.text}\n\n{c2.text}"
    merged_title = c1.section_title or c2.section_title

    merged_clause = Clause(
        clause_id=c1.clause_id,
        index=c1.index,
        text=merged_text,
        page_number=c1.page_number,
        section_title=merged_title,
        char_start=c1.char_start,
        char_end=c2.char_end,
    )

    new_clauses: list[Clause] = []
    idx = 1
    for i, c in enumerate(clauses):
        if i == first_idx:
            m = merged_clause.model_copy()
            m.index = idx
            m.clause_id = f"clause-{idx:03d}"
            new_clauses.append(m)
            idx += 1
        elif i == second_idx:
            continue
        else:
            c_copy = c.model_copy()
            c_copy.index = idx
            c_copy.clause_id = f"clause-{idx:03d}"
            new_clauses.append(c_copy)
            idx += 1

    return new_clauses
