from pathlib import Path
from app.engine.comparator import (
    align_lease_versions,
    compute_clause_similarity,
    describe_factual_changes,
    generate_word_diff_html,
    remap_comparison_alignment,
)
from app.engine.models import ClauseDiffStatus
from app.parsers import parse_document
from app.engine.segmenter import segment_document
from app.engine.pipeline import process_uploaded_document


SAMPLE_DIR = Path(__file__).resolve().parent.parent / "sample_contracts"


def get_demo_reviews():
    path_a = SAMPLE_DIR / "sample_lease_v1_original.txt"
    path_b = SAMPLE_DIR / "sample_lease_v2_renewal.txt"

    with open(path_a, "rb") as f:
        bytes_a = f.read()
    with open(path_b, "rb") as f:
        bytes_b = f.read()

    doc_a = process_uploaded_document(bytes_a, "sample_lease_v1_original.txt", path_a)
    doc_b = process_uploaded_document(bytes_b, "sample_lease_v2_renewal.txt", path_b)
    return doc_a, doc_b


def test_align_lease_versions():
    doc_a, doc_b = get_demo_reviews()
    comp = align_lease_versions(doc_a, doc_b)

    assert comp.comparison_id is not None
    assert comp.summary.total_alignments >= 8

    # We expect changed clauses (rent, late fee, deposit, renewal, early exit, entry)
    assert comp.summary.changed_count >= 5

    # We expect added clause in V2 (mandatory renter's insurance)
    added_aligns = [a for a in comp.alignments if a.status == ClauseDiffStatus.ADDED]
    assert len(added_aligns) >= 1
    assert any("insurance" in (a.clause_b.text.lower() if a.clause_b else "") for a in added_aligns)

    # Check factual descriptions on changed clauses
    rent_align = next((a for a in comp.alignments if a.clause_a and "2,000" in a.clause_a.text), None)
    assert rent_align is not None
    assert rent_align.status == ClauseDiffStatus.CHANGED
    assert "2,000" in rent_align.factual_summary
    assert "2,350" in rent_align.factual_summary

    # Verify no subjective legal risk words in factual descriptions
    for a in comp.alignments:
        summary_lower = a.factual_summary.lower()
        assert "illegal" not in summary_lower
        assert "unenforceable" not in summary_lower
        assert "high legal risk" not in summary_lower


def test_word_diff_html():
    text_a = "Rent is $2,000 per month due on the 1st."
    text_b = "Rent is $2,350 per month due on the 1st."
    diff_a, diff_b = generate_word_diff_html(text_a, text_b)

    assert '<del class="diff-del">$2,000</del>' in diff_a
    assert '<ins class="diff-add">$2,350</ins>' in diff_b


def test_remap_alignment():
    doc_a, doc_b = get_demo_reviews()
    comp = align_lease_versions(doc_a, doc_b)

    # Find first alignment with clause_a
    target = next(a for a in comp.alignments if a.clause_a and a.clause_b)
    align_id = target.alignment_id

    # Remap to decouple (target_clause_b_id = "none")
    updated = remap_comparison_alignment(comp, align_id, "none")
    remapped_target = next(a for a in updated.alignments if a.alignment_id == align_id)

    assert remapped_target.status == ClauseDiffStatus.REMOVED
    assert remapped_target.clause_b is None
