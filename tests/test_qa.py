from pathlib import Path
from app.engine.qa_engine import GroundedQAEngine
from app.engine.segmenter import segment_document
from app.parsers import parse_document


SAMPLE_DIR = Path(__file__).resolve().parent.parent / "sample_contracts"


def get_sample_clauses():
    txt_path = SAMPLE_DIR / "sample_residential_lease.txt"
    doc = parse_document(txt_path, "txt")
    return segment_document(doc)


def test_qa_answer_with_citations():
    clauses = get_sample_clauses()
    qa = GroundedQAEngine(clauses)

    res = qa.answer_question("What is the late fee and returned check fee?")
    assert not res.is_abstention
    assert "$150" in res.answer or "10%" in res.answer or "NSF" in res.answer or "$60" in res.answer
    assert len(res.citations) >= 1
    assert res.citations[0].clause_id.startswith("clause-")


def test_qa_abstention_on_unsupported_query():
    clauses = get_sample_clauses()
    qa = GroundedQAEngine(clauses)

    # Query not mentioned in the contract (e.g. pets, painting walls, solar panels)
    res = qa.answer_question("Are pets allowed, such as a Golden Retriever or domestic cat?")
    assert res.is_abstention
    assert "cannot be determined from the provided document text" in res.answer
    assert len(res.citations) == 0


def test_qa_empty_query():
    clauses = get_sample_clauses()
    qa = GroundedQAEngine(clauses)
    res = qa.answer_question("   ")
    assert res.is_abstention
