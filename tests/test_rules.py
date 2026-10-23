from app.engine.attention_rules import evaluate_attention
from app.engine.classifier import classify_clause
from app.engine.explainer import generate_counterparty_questions, generate_explanation
from app.engine.models import AttentionLabelEnum, CategoryEnum


def test_classifier_categories():
    # Termination
    res_term = classify_clause("Tenant may terminate early upon 60 days written notice to vacate.")
    assert res_term.category == CategoryEnum.TERMINATION
    assert res_term.confidence > 0.4

    # Payment
    res_pay = classify_clause("Monthly rent is $2,200 due on the 1st of the month with late fee of $150.")
    assert res_pay.category == CategoryEnum.PAYMENT_FEES
    assert res_pay.confidence > 0.4

    # Deposit
    res_dep = classify_clause("Tenant shall deposit $3,500 as security deposit to be returned within 30 days.")
    assert res_dep.category == CategoryEnum.SECURITY_DEPOSIT
    assert res_dep.confidence > 0.4

    # Auto-renewal
    res_renew = classify_clause("This lease shall automatically renew for an additional 12 months unless notice is given.")
    assert res_renew.category == CategoryEnum.AUTO_RENEWAL
    assert res_renew.confidence > 0.4

    # Repairs & Maintenance
    res_rep = classify_clause("Landlord shall maintain plumbing and electrical systems, while tenant requests repairs promptly.")
    assert res_rep.category == CategoryEnum.REPAIRS_MAINTENANCE
    assert res_rep.confidence > 0.4

    # Landlord Entry
    res_entry = classify_clause("Landlord may enter premises upon 24 hours written notice to inspect the property.")
    assert res_entry.category == CategoryEnum.LANDLORD_ENTRY
    assert res_entry.confidence > 0.4

    # Liability & Indemnification
    res_liab = classify_clause("Tenant agrees to hold harmless the landlord from all claims and maintain renter's insurance.")
    assert res_liab.category in (CategoryEnum.LIABILITY, CategoryEnum.LIABILITY_ENTRY)
    assert res_liab.confidence > 0.4

    # Pets & Rules
    res_pet = classify_clause("Pets are allowed subject to a $300 pet deposit, $25 pet rent, and compliance with quiet hours.")
    assert res_pet.category == CategoryEnum.PETS_RULES
    assert res_pet.confidence > 0.4


def test_attention_rules_evaluation():
    # Strict attention: 3 months early termination fee
    eval_term = evaluate_attention(
        CategoryEnum.TERMINATION,
        "Tenant must pay an early termination fee equal to 3 months rent and forfeit deposit.",
        confidence=0.9
    )
    assert eval_term.label == AttentionLabelEnum.REVIEW_CAREFULLY
    assert "RULE-TERM-01" in eval_term.rule_ids
    assert any("penalty" in r.lower() for r in eval_term.flag_reasons)

    # Strict attention: High late fee > 7%
    eval_pay = evaluate_attention(
        CategoryEnum.PAYMENT_FEES,
        "Late fee of 10% of monthly rent applies after the 3rd.",
        confidence=0.85
    )
    assert eval_pay.label == AttentionLabelEnum.REVIEW_CAREFULLY
    assert "RULE-PAY-01" in eval_pay.rule_ids

    # Strict attention: Repairs - tenant responsible for major structural repairs
    eval_rep = evaluate_attention(
        CategoryEnum.REPAIRS_MAINTENANCE,
        "Tenant shall be responsible for all structural, roof, and plumbing repairs.",
        confidence=0.85
    )
    assert eval_rep.label == AttentionLabelEnum.REVIEW_CAREFULLY
    assert "RULE-REP-01" in eval_rep.rule_ids

    # Strict attention: Pets - non-refundable fee + monthly pet rent
    eval_pet = evaluate_attention(
        CategoryEnum.PETS_RULES,
        "A non-refundable pet fee of $300 and $50 monthly pet rent shall apply.",
        confidence=0.85
    )
    assert eval_pet.label == AttentionLabelEnum.REVIEW_CAREFULLY
    assert "RULE-PET-01" in eval_pet.rule_ids

    # Standard / No issue detected
    eval_std = evaluate_attention(
        CategoryEnum.PAYMENT_FEES,
        "Rent is $1,800 due on the 1st. Standard late fee of $25 applies after 5 days grace period.",
        confidence=0.85
    )
    assert eval_std.label in (AttentionLabelEnum.NO_ISSUE, AttentionLabelEnum.WORTH_CHECKING)


def test_plain_explanation_and_questions():
    cat = CategoryEnum.TERMINATION
    text = "Tenant must provide 60 days written notice to vacate and pay 2 months rent early termination fee."
    flags = ["Requires 2 months rent early termination penalty."]

    explanation = generate_explanation(cat, text, flags)
    assert "60 days" in explanation
    assert "early surrender fee" in explanation or "terminate" in explanation

    questions = generate_counterparty_questions(cat, flags)
    assert len(questions) >= 2
    assert any("penalty" in q.lower() or "fee" in q.lower() for q in questions)
