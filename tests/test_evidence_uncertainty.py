from app.engine.attention_rules import evaluate_attention
from app.engine.models import AttentionLabelEnum, CategoryEnum
from app.engine.qa_engine import GroundedQAEngine
from app.engine.segmenter import segment_document
from app.parsers.base import ExtractedDocument


def test_evidence_snippets_extraction():
    # 1. Termination with early fee and long notice
    res_term = evaluate_attention(
        CategoryEnum.TERMINATION,
        "Tenant may terminate early upon 90 days written notice and payment of 3 months rent penalty.",
        confidence=0.95
    )
    assert res_term.label == AttentionLabelEnum.REVIEW_CAREFULLY
    assert "3 months rent" in res_term.evidence_snippets
    assert "90 days written notice" in res_term.evidence_snippets

    # 2. Payment with late fee & daily fee
    res_pay = evaluate_attention(
        CategoryEnum.PAYMENT_FEES,
        "Rent is due on the 1st. If late, a fee of $150 late fee plus $10 per day shall apply.",
        confidence=0.90
    )
    assert res_pay.label == AttentionLabelEnum.REVIEW_CAREFULLY
    assert any("$150" in s for s in res_pay.evidence_snippets)
    assert any("$10 per day" in s or "$10" in s for s in res_pay.evidence_snippets)


def test_ambiguous_clause_uncertainty():
    # Ambiguous late fee without dollar amount
    res_ambiguous = evaluate_attention(
        CategoryEnum.PAYMENT_FEES,
        "Tenant agrees that a reasonable late fee as determined by management shall apply to late rent.",
        confidence=0.85
    )
    assert res_ambiguous.label == AttentionLabelEnum.UNCERTAIN
    assert res_ambiguous.uncertainty_note is not None
    assert "unspecified" in res_ambiguous.uncertainty_note.lower() or "clarification" in res_ambiguous.uncertainty_note.lower()


def test_weak_confidence_uncertainty():
    # Low confidence categorization
    res_low = evaluate_attention(
        CategoryEnum.AUTO_RENEWAL,
        "The parties may discuss renewal options later.",
        confidence=0.30
    )
    assert res_low.label == AttentionLabelEnum.UNCERTAIN
    assert "low" in (res_low.uncertainty_note or "").lower()


def test_unsupported_question_strict_abstention():
    doc_text = """RESIDENTIAL LEASE AGREEMENT
SECTION 1. RENT
Monthly rent is $1,500 due on the 1st of each month.

SECTION 2. TERM
This lease shall run for 12 months.
"""
    doc = ExtractedDocument(raw_text=doc_text, file_type="txt", page_count=1)
    clauses = segment_document(doc)
    qa = GroundedQAEngine(clauses)

    # Ask about pets (unmentioned)
    res_pets = qa.answer_question("Are dogs or domestic pets allowed in the apartment?")
    assert res_pets.is_abstention
    assert len(res_pets.citations) == 0
    assert "cannot be determined from the provided document text" in res_pets.answer

    # Ask about satellite dish (unmentioned)
    res_dish = qa.answer_question("Can I install a satellite dish on the balcony?")
    assert res_dish.is_abstention
    assert len(res_dish.citations) == 0
