from app.engine.models import (
    AttentionLabelEnum,
    CategoryEnum,
    Clause,
    ClauseAlignment,
    ClauseDiffStatus,
    QAResponse,
)
from app.engine.multilingual import (
    TRANSLATION_DISCLAIMER_ES,
    localize_clause,
    localize_comparison_alignment,
    localize_qa_response,
    normalize_cross_lingual_query,
    translate_counterparty_questions,
    translate_explanation,
)
from app.engine.qa_engine import GroundedQAEngine


def test_multilingual_clause_localization():
    clause = Clause(
        clause_id="clause-01",
        index=1,
        text="Tenant may terminate early upon 60 days written notice and payment of 2 months rent early surrender fee.",
        section_title="EARLY TERMINATION",
        category=CategoryEnum.TERMINATION,
        attention_label=AttentionLabelEnum.REVIEW_CAREFULLY,
        flag_reasons=["Requires substantial early termination penalty (2 months' rent)."],
        rule_ids=["RULE-TERM-01"],
        evidence_snippets=["2 months rent"],
        plain_explanation="Requires 60 days notice and 2 months rent fee.",
        counterparty_questions=["Under what circumstances can fee be waived?"],
    )

    localized = localize_clause(clause, lang="es")
    assert localized.language == "es"
    assert localized.translated_category == "Terminación y Salida Anticipada"
    assert localized.translated_label == "Revisar cuidadosamente"
    assert "rescisión del contrato" in localized.translated_explanation.lower()
    assert len(localized.translated_questions) >= 1
    # Check that verbatim English text is NEVER modified
    assert localized.text == clause.text


def test_multilingual_cross_lingual_qa():
    doc_clauses = [
        Clause(
            clause_id="clause-01",
            index=1,
            text="Monthly rent is $1,800 due on the first day of each month. A late fee of $75 applies after the 5th.",
            section_title="RENT AND LATE CHARGES",
            category=CategoryEnum.PAYMENT_FEES,
        ),
        Clause(
            clause_id="clause-02",
            index=2,
            text="Resident shall pay a refundable security deposit of $1,800. Deposit is returned within 21 days.",
            section_title="SECURITY DEPOSIT",
            category=CategoryEnum.SECURITY_DEPOSIT,
        ),
        Clause(
            clause_id="clause-03",
            index=3,
            text="Pets are permitted subject to a $250 pet fee and $35 monthly pet rent.",
            section_title="PET POLICY",
            category=CategoryEnum.PETS_RULES,
        ),
    ]

    qa = GroundedQAEngine(doc_clauses)

    # 1. Ask in Spanish about late fee
    resp_late = qa.answer_question("¿Cuál es el cargo por demora o mora?", lang="es")
    assert not resp_late.is_abstention
    assert len(resp_late.citations) > 0
    assert "$75" in resp_late.answer or "$75" in (resp_late.translated_answer or "")
    # Check original citation snippet contains verbatim English
    assert "$75" in resp_late.citations[0].snippet

    # 2. Ask in Spanish about pets
    resp_pets = qa.answer_question("¿Se permiten mascotas o perros?", lang="es")
    assert not resp_pets.is_abstention
    assert len(resp_pets.citations) > 0
    assert "250" in resp_pets.citations[0].snippet

    # 3. Ask in Spanish about unsupported topic (Abstention)
    resp_unsupported = qa.answer_question("¿Puedo pintar las paredes de color rojo?", lang="es")
    assert resp_unsupported.is_abstention
    assert len(resp_unsupported.citations) == 0
    assert "no se puede determinar" in (resp_unsupported.translated_answer or "").lower()


def test_multilingual_comparison_localization():
    align = ClauseAlignment(
        alignment_id="align-01",
        status=ClauseDiffStatus.CHANGED,
        factual_summary="Late fee changed from $50 to $150.",
        attention_change_summary="Attention label changed.",
    )

    localized = localize_comparison_alignment(align, lang="es")
    assert localized.language == "es"
    assert localized.translated_status == "Modificada"
    assert "El recargo por mora cambió de $50 a $150." in (localized.translated_factual_summary or "")
