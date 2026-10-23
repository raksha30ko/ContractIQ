from pathlib import Path
from app.engine.segmenter import merge_adjacent_clauses, segment_document, split_clause_at
from app.parsers import parse_document


SAMPLE_DIR = Path(__file__).resolve().parent.parent / "sample_contracts"


def test_segment_document():
    txt_path = SAMPLE_DIR / "sample_residential_lease.txt"
    doc = parse_document(txt_path, "txt")
    clauses = segment_document(doc)

    assert len(clauses) >= 8
    titles = [c.section_title for c in clauses if c.section_title]
    assert any("RENT" in t.upper() or "PAYMENT" in t.upper() for t in titles)
    assert any("TERMINATION" in t.upper() for t in titles)
    assert any("SECURITY DEPOSIT" in t.upper() for t in titles)

    for c in clauses:
        assert c.clause_id.startswith("clause-")
        assert c.char_end > c.char_start
        assert len(c.text.strip()) > 0
        assert c.page_number >= 1


def test_split_clause():
    txt_path = SAMPLE_DIR / "sample_residential_lease.txt"
    doc = parse_document(txt_path, "txt")
    clauses = segment_document(doc)
    original_count = len(clauses)

    target_id = clauses[2].clause_id
    split_pos = len(clauses[2].text) // 2

    updated = split_clause_at(clauses, target_id, split_pos)
    assert len(updated) == original_count + 1


def test_merge_clauses():
    txt_path = SAMPLE_DIR / "sample_residential_lease.txt"
    doc = parse_document(txt_path, "txt")
    clauses = segment_document(doc)
    original_count = len(clauses)

    c1_id = clauses[0].clause_id
    c2_id = clauses[1].clause_id

    merged = merge_adjacent_clauses(clauses, c1_id, c2_id)
    assert len(merged) == original_count - 1
    assert clauses[0].text in merged[0].text
    assert clauses[1].text in merged[0].text
