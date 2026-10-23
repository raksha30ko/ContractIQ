from datetime import datetime, timezone
from pathlib import Path
from app.config import settings
from app.core.logging import log_event
from app.core.security import generate_session_id
from app.engine.attention_rules import evaluate_attention
from app.engine.classifier import classify_clause
from app.engine.explainer import generate_counterparty_questions, generate_explanation
from app.engine.models import Clause, DocumentMetadata, DocumentReview
from app.engine.segmenter import segment_document
from app.parsers import parse_document
from app.parsers.validator import validate_file_upload
from app.storage.session_store import session_store


def process_uploaded_document(
    file_bytes: bytes,
    filename: str,
    temp_path: Path
) -> DocumentReview:
    """
    Execute the full end-to-end processing pipeline on an uploaded contract:
    Validation -> Extraction -> Segmentation -> Classification -> Attention Rules -> Explanations -> Storage.
    """
    session_id = generate_session_id()

    # 1. Validation
    extension = validate_file_upload(temp_path, filename)
    file_size = len(file_bytes)

    log_event("pipeline_start", session_id=session_id, details={
        "extension": extension,
        "file_size": file_size,
    })

    # 2. Text & Structure Extraction
    extracted_doc = parse_document(temp_path, extension)

    # 3. Clause Segmentation
    raw_clauses = segment_document(extracted_doc)

    # 4. Clause Analysis (Classification + Attention + Explanations)
    enriched_clauses: list[Clause] = []
    carefully_count = 0
    checking_count = 0
    no_issue_count = 0
    uncertain_count = 0

    for c in raw_clauses:
        # Category classification
        match_res = classify_clause(c.text, c.section_title or "")
        c.category = match_res.category
        c.category_confidence = match_res.confidence

        # Attention rules evaluation
        eval_res = evaluate_attention(c.category, c.text, c.category_confidence)
        c.attention_label = eval_res.label
        c.flag_reasons = eval_res.flag_reasons
        c.rule_ids = eval_res.rule_ids
        c.evidence_snippets = eval_res.evidence_snippets
        c.uncertainty_note = eval_res.uncertainty_note

        # Grounded explanation & counterparty questions
        c.plain_explanation = generate_explanation(c.category, c.text, c.flag_reasons)
        c.counterparty_questions = generate_counterparty_questions(c.category, c.flag_reasons)

        # Flag tallying
        label_val = c.attention_label.value
        if label_val == "Review carefully":
            carefully_count += 1
        elif label_val == "Worth checking":
            checking_count += 1
        elif label_val == "Uncertain / needs manual review":
            uncertain_count += 1
        else:
            no_issue_count += 1

        enriched_clauses.append(c)

    metadata = DocumentMetadata(
        session_id=session_id,
        filename=filename,
        file_type=extension.upper(),
        file_size_bytes=file_size,
        page_count=extracted_doc.page_count,
        created_at=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        domain=settings.SUPPORTED_DOMAIN,
        jurisdiction=settings.SUPPORTED_JURISDICTION,
    )

    review = DocumentReview(
        metadata=metadata,
        clauses=enriched_clauses,
        flagged_review_carefully_count=carefully_count,
        flagged_worth_checking_count=checking_count,
        no_issue_count=no_issue_count,
        uncertain_count=uncertain_count,
        total_clauses=len(enriched_clauses),
    )

    # 5. Persist in isolated session storage
    session_store.save_session(
        session_id=session_id,
        review=review,
        raw_file_bytes=file_bytes,
        filename=filename
    )

    log_event("pipeline_complete", session_id=session_id, details={
        "total_clauses": len(enriched_clauses),
        "flagged_carefully": carefully_count,
        "flagged_worth_checking": checking_count,
    })

    return review
