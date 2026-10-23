import re
from typing import NamedTuple
from app.engine.models import AttentionLabelEnum, CategoryEnum


class RuleEvaluationResult(NamedTuple):
    label: AttentionLabelEnum
    flag_reasons: list[str]
    rule_ids: list[str]
    evidence_snippets: list[str]
    uncertainty_note: str | None


def evaluate_attention(
    category: CategoryEnum,
    text: str,
    confidence: float
) -> RuleEvaluationResult:
    """
    Evaluate a clause using explicit, transparent benchmark rules.
    Extracts verbatim evidence snippets and explicitly flags uncertain/ambiguous clauses.
    Does not produce a legal risk score, but rather flags operational and consumer attention areas.
    """
    text_lower = text.lower()
    flag_reasons: list[str] = []
    rule_ids: list[str] = []
    evidence_snippets: list[str] = []
    uncertainty_note: str | None = None

    # Handle uncertain categorization or weak evidence
    if category != CategoryEnum.OTHER and confidence < 0.40:
        return RuleEvaluationResult(
            label=AttentionLabelEnum.UNCERTAIN,
            flag_reasons=["Clause contains relevant terms but context is incomplete or boundary is ambiguous."],
            rule_ids=["RULE-UNCERTAIN-01"],
            evidence_snippets=[],
            uncertainty_note="Confidence in clause categorization is low. Inspect surrounding text to verify context."
        )

    # 1. TERMINATION & EARLY EXIT
    if category == CategoryEnum.TERMINATION:
        # Check early termination penalties
        et_penalty = re.search(r"(\d+)\s+months?['\s]+rent", text_lower)
        if et_penalty and int(et_penalty.group(1)) >= 2:
            flag_reasons.append(
                f"Requires substantial early termination penalty ({et_penalty.group(1)} months' rent)."
            )
            rule_ids.append("RULE-TERM-01")
            evidence_snippets.append(et_penalty.group(0))

        if "forfeit" in text_lower and ("deposit" in text_lower or "all prepaid" in text_lower):
            flag_reasons.append("Specifies automatic forfeiture of security deposit or prepaid rent upon early termination.")
            rule_ids.append("RULE-TERM-02")
            forfeit_m = re.search(r"\b(?:forfeit\w*|forfeiture)\b[^\.\n]*?(?:deposit|rent)?", text_lower)
            evidence_snippets.append(forfeit_m.group(0) if forfeit_m else "forfeited")

        # Check for immediate termination / eviction waivers
        waiver_m = re.search(r"\b(?:waive(?:s)?\s+(?:any\s+)?notice|without\s+notice\s+or\s+demand|immediate\s+possession)\b", text_lower)
        if waiver_m:
            flag_reasons.append("Mentions waiver of statutory notice or immediate possession without standard cure period.")
            rule_ids.append("RULE-TERM-03")
            evidence_snippets.append(waiver_m.group(0))

        # Notice to vacate
        notice_days = re.search(r"(\d{1,2})\s+days?['\s]+(?:written\s+)?notice", text_lower)
        if notice_days:
            days = int(notice_days.group(1))
            if days < 30:
                flag_reasons.append(f"Specifies a short notice period of {days} days (standard is 30 days).")
                rule_ids.append("RULE-TERM-04")
                evidence_snippets.append(notice_days.group(0))
            elif days > 60:
                flag_reasons.append(f"Requires an unusually long notice period of {days} days before vacating.")
                rule_ids.append("RULE-TERM-05")
                evidence_snippets.append(notice_days.group(0))

        # Ambiguous termination check
        if not et_penalty and not notice_days and ("liquidated damages" in text_lower or "penalty as determined" in text_lower):
            return RuleEvaluationResult(
                label=AttentionLabelEnum.UNCERTAIN,
                flag_reasons=["Termination mentions damages or penalties but does not specify a fixed dollar amount or notice deadline."],
                rule_ids=["RULE-TERM-UNCERTAIN"],
                evidence_snippets=["liquidated damages"],
                uncertainty_note="Early termination conditions are ambiguous. Ask landlord for written clarification of exit costs."
            )

        if any(r in rule_ids for r in ["RULE-TERM-01", "RULE-TERM-02", "RULE-TERM-03"]):
            return RuleEvaluationResult(AttentionLabelEnum.REVIEW_CAREFULLY, flag_reasons, rule_ids, evidence_snippets, None)
        elif flag_reasons:
            return RuleEvaluationResult(AttentionLabelEnum.WORTH_CHECKING, flag_reasons, rule_ids, evidence_snippets, None)
        else:
            return RuleEvaluationResult(
                AttentionLabelEnum.NO_ISSUE,
                ["Clause specifies standard termination/default provisions without triggering high-attention flags."],
                ["RULE-TERM-STD"],
                evidence_snippets,
                None
            )

    # 2. PAYMENT, RENT & LATE FEES
    elif category == CategoryEnum.PAYMENT_FEES:
        # Late fee amount checks
        fee_pct = re.search(r"(\d{1,2})%\s+(?:of|as)?\s+(?:the\s+)?(?:monthly\s+)?rent", text_lower)
        if fee_pct and float(fee_pct.group(1)) > 7.0:
            flag_reasons.append(f"Late fee of {fee_pct.group(1)}% exceeds standard consumer guidelines (typically <= 5%).")
            rule_ids.append("RULE-PAY-01")
            evidence_snippets.append(fee_pct.group(0))

        fixed_fee = re.search(r"\$(\d{2,4})\s+late\s+(?:fee|charge)", text_lower)
        if fixed_fee and float(fixed_fee.group(1)) >= 100.0:
            flag_reasons.append(f"Flat late fee of ${fixed_fee.group(1)} is high relative to typical benchmark leases.")
            rule_ids.append("RULE-PAY-02")
            evidence_snippets.append(fixed_fee.group(0))

        # Compounding daily fee
        daily_fee = re.search(r"\$(\d+)\s+(?:per|each|\/)\s*day", text_lower)
        if daily_fee:
            flag_reasons.append("Assesses compounding daily late fees in addition to or in lieu of a one-time late fee.")
            rule_ids.append("RULE-PAY-03")
            evidence_snippets.append(daily_fee.group(0))

        # Grace period check
        grace = re.search(r"(\d{1,2})\s+days?['\s]+grace\s+period", text_lower)
        if grace and int(grace.group(1)) < 3:
            flag_reasons.append(f"Very short grace period of only {grace.group(1)} days before late fees apply.")
            rule_ids.append("RULE-PAY-04")
            evidence_snippets.append(grace.group(0))
        elif "no grace period" in text_lower or re.search(r"due\s+on\s+the\s+1st.*late\s+on\s+the\s+2nd", text_lower):
            flag_reasons.append("No grace period provided; late charges apply immediately after the due date.")
            rule_ids.append("RULE-PAY-05")
            evidence_snippets.append("no grace period")

        # Ambiguous late fee
        if "late fee" in text_lower and not (fee_pct or fixed_fee or daily_fee):
            if "reasonable late fee" in text_lower or "fee as determined" in text_lower:
                return RuleEvaluationResult(
                    label=AttentionLabelEnum.UNCERTAIN,
                    flag_reasons=["Late fee is referenced as 'reasonable' or variable without stating an exact dollar amount or formula."],
                    rule_ids=["RULE-PAY-UNCERTAIN"],
                    evidence_snippets=["reasonable late fee"],
                    uncertainty_note="Unspecified fee amount. Confirm the exact late fee schedule with the landlord in writing."
                )

        if any(r in rule_ids for r in ["RULE-PAY-01", "RULE-PAY-02", "RULE-PAY-03", "RULE-PAY-05"]):
            return RuleEvaluationResult(AttentionLabelEnum.REVIEW_CAREFULLY, flag_reasons, rule_ids, evidence_snippets, None)
        elif flag_reasons:
            return RuleEvaluationResult(AttentionLabelEnum.WORTH_CHECKING, flag_reasons, rule_ids, evidence_snippets, None)
        else:
            return RuleEvaluationResult(
                AttentionLabelEnum.NO_ISSUE,
                ["Payment terms and late fee schedules follow standard residential conventions."],
                ["RULE-PAY-STD"],
                evidence_snippets,
                None
            )

    # 3. SECURITY DEPOSITS
    elif category == CategoryEnum.SECURITY_DEPOSIT:
        # Deposit return days
        return_days = re.search(r"(\d{1,3})\s+days?.*(?:return|refund)", text_lower)
        if return_days and int(return_days.group(1)) > 30:
            flag_reasons.append(f"Deposit return window ({return_days.group(1)} days) exceeds standard 21-30 day consumer timelines.")
            rule_ids.append("RULE-DEP-01")
            evidence_snippets.append(return_days.group(0))

        # Non-refundable or wear & tear deduction
        if "non-refundable" in text_lower:
            flag_reasons.append("Identifies portion of deposit as 'non-refundable'.")
            rule_ids.append("RULE-DEP-02")
            evidence_snippets.append("non-refundable")

        wear_m = re.search(r"deduct(?:ed)?\s+for\s+normal\s+wear\s+and\s+tear", text_lower)
        if wear_m:
            flag_reasons.append("Permits deductions for normal wear and tear (standard rules typically prohibit wear-and-tear deductions).")
            rule_ids.append("RULE-DEP-03")
            evidence_snippets.append(wear_m.group(0))

        # Mandatory automatic cleaning deduction
        clean_m = re.search(r"(?:mandatory|automatic)\s+(?:carpet|cleaning)\s+(?:fee|deduction)", text_lower)
        if clean_m:
            flag_reasons.append("Mandatory cleaning deduction regardless of the premises' actual move-out condition.")
            rule_ids.append("RULE-DEP-04")
            evidence_snippets.append(clean_m.group(0))

        # Ambiguous deposit return timeline
        if not return_days and ("return of deposit" in text_lower or "refund" in text_lower) and "statute" in text_lower:
            return RuleEvaluationResult(
                label=AttentionLabelEnum.UNCERTAIN,
                flag_reasons=["Deposit return timeline refers to applicable law without specifying an exact day limit."],
                rule_ids=["RULE-DEP-UNCERTAIN"],
                evidence_snippets=["in accordance with law"],
                uncertainty_note="Deposit return deadline is not stated as a specific number of days. Verify the return period."
            )

        if any(r in rule_ids for r in ["RULE-DEP-01", "RULE-DEP-02", "RULE-DEP-03"]):
            return RuleEvaluationResult(AttentionLabelEnum.REVIEW_CAREFULLY, flag_reasons, rule_ids, evidence_snippets, None)
        elif flag_reasons:
            return RuleEvaluationResult(AttentionLabelEnum.WORTH_CHECKING, flag_reasons, rule_ids, evidence_snippets, None)
        else:
            return RuleEvaluationResult(
                AttentionLabelEnum.NO_ISSUE,
                ["Security deposit terms align with standard refund timelines and permitted deduction guidelines."],
                ["RULE-DEP-STD"],
                evidence_snippets,
                None
            )

    # 4. AUTO-RENEWAL & HOLDOVER
    elif category == CategoryEnum.AUTO_RENEWAL:
        # Full year auto-renewal
        yr_renew = re.search(r"automatically\s+renew(?:ed|s)?\s+for\s+(?:an\s+additional|another)\s+(?:year|12\s+months|one\s+year)", text_lower)
        if yr_renew:
            flag_reasons.append("Automatically locks into another full 1-year term if not cancelled, rather than converting month-to-month.")
            rule_ids.append("RULE-RENEW-01")
            evidence_snippets.append(yr_renew.group(0))

        # Long notice requirement
        renewal_notice = re.search(r"(\d{2,3})\s+days?['\s]+notice.*(?:renew|cancel|non-renewal)", text_lower)
        if renewal_notice and int(renewal_notice.group(1)) >= 60:
            flag_reasons.append(f"Requires notice {renewal_notice.group(1)} days in advance to prevent automatic renewal.")
            rule_ids.append("RULE-RENEW-02")
            evidence_snippets.append(renewal_notice.group(0))

        # Holdover rent multiplier (150%, 200%, double)
        holdover_m = re.search(r"(?:200%|double|twice\s+the|150%)\s+(?:the\s+)?(?:monthly\s+)?rent", text_lower)
        if holdover_m:
            flag_reasons.append("Imposes severe rent escalation (150% - 200%) if tenant holds over after lease expiration.")
            rule_ids.append("RULE-RENEW-03")
            evidence_snippets.append(holdover_m.group(0))

        if any(r in rule_ids for r in ["RULE-RENEW-01", "RULE-RENEW-02"]):
            return RuleEvaluationResult(AttentionLabelEnum.REVIEW_CAREFULLY, flag_reasons, rule_ids, evidence_snippets, None)
        elif flag_reasons:
            return RuleEvaluationResult(AttentionLabelEnum.WORTH_CHECKING, flag_reasons, rule_ids, evidence_snippets, None)
        else:
            return RuleEvaluationResult(
                AttentionLabelEnum.NO_ISSUE,
                ["Renewal and holdover terms match standard month-to-month transition rules."],
                ["RULE-RENEW-STD"],
                evidence_snippets,
                None
            )

    # 5. REPAIRS & MAINTENANCE
    elif category == CategoryEnum.REPAIRS_MAINTENANCE:
        # Tenant responsible for structural / major repairs
        if re.search(r"tenant\s+(?:shall\s+be\s+responsible\s+for|must\s+pay\s+for|is\s+responsible\s+for)[^\.\n]*?(?:structural|roof|hvac|major)[^\.\n]*?repairs?", text_lower):
            flag_reasons.append("Assigns tenant financial responsibility for major structural, plumbing, or HVAC repairs (traditionally landlord obligation).")
            rule_ids.append("RULE-REP-01")
            evidence_snippets.append("responsible for structural/major repairs")

        # Deductible or service fee per repair call
        deductible_m = re.search(r"\$(\d{2,3})\s+(?:deductible|service\s+fee|per\s+repair|copay)", text_lower)
        if not deductible_m:
            deductible_m = re.search(r"tenant\s+pays\s+the\s+first\s+\$(\d+)", text_lower)
        if deductible_m:
            flag_reasons.append(f"Requires tenant to pay a deductible or fee of ${deductible_m.group(1)} per maintenance repair request.")
            rule_ids.append("RULE-REP-02")
            evidence_snippets.append(deductible_m.group(0))

        # Ambiguous repair timeline
        if "repairs" in text_lower and ("sole discretion" in text_lower or "at landlord's discretion" in text_lower):
            return RuleEvaluationResult(
                label=AttentionLabelEnum.UNCERTAIN,
                flag_reasons=["Maintenance response timeline and performance are at landlord's sole discretion without defined emergency commitments."],
                rule_ids=["RULE-REP-UNCERTAIN"],
                evidence_snippets=["sole discretion"],
                uncertainty_note="Maintenance turnaround times are discretionary. Request written standards for emergency repair response times."
            )

        if "RULE-REP-01" in rule_ids:
            return RuleEvaluationResult(AttentionLabelEnum.REVIEW_CAREFULLY, flag_reasons, rule_ids, evidence_snippets, None)
        elif flag_reasons:
            return RuleEvaluationResult(AttentionLabelEnum.WORTH_CHECKING, flag_reasons, rule_ids, evidence_snippets, None)
        else:
            return RuleEvaluationResult(
                AttentionLabelEnum.NO_ISSUE,
                ["Maintenance duties assign standard upkeep to tenant and structural/system repairs to landlord."],
                ["RULE-REP-STD"],
                evidence_snippets,
                None
            )

    # 6. LANDLORD ENTRY RIGHTS
    elif category == CategoryEnum.LANDLORD_ENTRY:
        entry_hours = re.search(r"(\d{1,2})\s+hours?['\s]+(?:prior\s+)?notice", text_lower)
        if entry_hours and int(entry_hours.group(1)) < 24:
            flag_reasons.append(f"Landlord entry permitted with only {entry_hours.group(1)} hours' notice (standard benchmark is 24-48 hours).")
            rule_ids.append("RULE-ENTRY-01")
            evidence_snippets.append(entry_hours.group(0))

        if "without notice at any time" in text_lower or "enter at any time without notice" in text_lower:
            flag_reasons.append("Allows landlord entry at any time without advance notice for non-emergencies.")
            rule_ids.append("RULE-ENTRY-02")
            evidence_snippets.append("enter at any time without notice")

        if "reasonable notice" in text_lower and not entry_hours:
            return RuleEvaluationResult(
                label=AttentionLabelEnum.UNCERTAIN,
                flag_reasons=["Specifies 'reasonable notice' for entry without defining the exact number of hours in advance."],
                rule_ids=["RULE-ENTRY-UNCERTAIN"],
                evidence_snippets=["reasonable notice"],
                uncertainty_note="Notice period is not defined in hours or days. Ask landlord to confirm a minimum 24-hour advance notice requirement in writing."
            )

        if any(r in rule_ids for r in ["RULE-ENTRY-01", "RULE-ENTRY-02"]):
            return RuleEvaluationResult(AttentionLabelEnum.REVIEW_CAREFULLY, flag_reasons, rule_ids, evidence_snippets, None)
        elif flag_reasons:
            return RuleEvaluationResult(AttentionLabelEnum.WORTH_CHECKING, flag_reasons, rule_ids, evidence_snippets, None)
        else:
            return RuleEvaluationResult(
                AttentionLabelEnum.NO_ISSUE,
                ["Landlord entry provisions align with standard 24-hour advance notice guidelines."],
                ["RULE-ENTRY-STD"],
                evidence_snippets,
                None
            )

    # 7. LIABILITY & INDEMNIFICATION
    elif category == CategoryEnum.LIABILITY:
        # Broad waiver of landlord liability
        if re.search(r"landlord\s+shall\s+not\s+be\s+liable.*(?:negligence|injury|damage|theft)", text_lower):
            flag_reasons.append("Broad waiver of landlord liability for injury, theft, or property damage on the premises.")
            rule_ids.append("RULE-LIAB-01")
            evidence_snippets.append("landlord shall not be liable")

        # Broad indemnification
        if "hold harmless" in text_lower and ("all claims" in text_lower or "any and all" in text_lower):
            flag_reasons.append("Broad tenant indemnification requiring tenant to hold landlord harmless from all claims.")
            rule_ids.append("RULE-LIAB-02")
            evidence_snippets.append("hold harmless")

        # Renter's insurance requirement
        if "renter's insurance" in text_lower or "renters insurance" in text_lower:
            flag_reasons.append("Requires tenant to maintain active renter's liability insurance policy.")
            rule_ids.append("RULE-LIAB-03")
            evidence_snippets.append("renter's insurance")

        if any(r in rule_ids for r in ["RULE-LIAB-01", "RULE-LIAB-02"]):
            return RuleEvaluationResult(AttentionLabelEnum.REVIEW_CAREFULLY, flag_reasons, rule_ids, evidence_snippets, None)
        elif flag_reasons:
            return RuleEvaluationResult(AttentionLabelEnum.WORTH_CHECKING, flag_reasons, rule_ids, evidence_snippets, None)
        else:
            return RuleEvaluationResult(
                AttentionLabelEnum.NO_ISSUE,
                ["Liability and insurance provisions reflect standard residential risk allocations."],
                ["RULE-LIAB-STD"],
                evidence_snippets,
                None
            )

    # 8. PETS & GENERAL RULES
    elif category == CategoryEnum.PETS_RULES:
        # Multiple fees: non-refundable fee AND monthly pet rent
        pet_fee = "non-refundable" in text_lower and "pet" in text_lower
        pet_rent = re.search(r"\$(\d+)\s+(?:per\s+month|monthly)\s+pet\s+rent", text_lower)
        pet_dep = re.search(r"\$(\d+)\s+pet\s+deposit", text_lower)

        if pet_fee and pet_rent:
            flag_reasons.append("Charges both a non-refundable pet fee and ongoing monthly pet rent.")
            rule_ids.append("RULE-PET-01")
            evidence_snippets.append("non-refundable pet fee and monthly pet rent")
        elif pet_fee:
            flag_reasons.append("Charges a non-refundable pet fee in addition to security deposits.")
            rule_ids.append("RULE-PET-02")
            evidence_snippets.append("non-refundable pet fee")

        if ("no pets" in text_lower or "pets are strictly prohibited" in text_lower) and not ("service" in text_lower or "assistance" in text_lower):
            flag_reasons.append("Strict prohibition on pets without explicit statutory exception for service or assistance animals.")
            rule_ids.append("RULE-PET-03")
            evidence_snippets.append("no pets allowed")

        if "discretion of landlord" in text_lower and "pet" in text_lower:
            return RuleEvaluationResult(
                label=AttentionLabelEnum.UNCERTAIN,
                flag_reasons=["Pet policy is subject to landlord's unilateral discretion without published rules or fee schedule."],
                rule_ids=["RULE-PET-UNCERTAIN"],
                evidence_snippets=["discretion of landlord"],
                uncertainty_note="Pet approval terms and fees are not detailed. Obtain the pet addendum and fee schedule in writing before signing."
            )

        if "RULE-PET-01" in rule_ids:
            return RuleEvaluationResult(AttentionLabelEnum.REVIEW_CAREFULLY, flag_reasons, rule_ids, evidence_snippets, None)
        elif flag_reasons:
            return RuleEvaluationResult(AttentionLabelEnum.WORTH_CHECKING, flag_reasons, rule_ids, evidence_snippets, None)
        else:
            return RuleEvaluationResult(
                AttentionLabelEnum.NO_ISSUE,
                ["Pet and community rules follow standard transparent residential guidelines."],
                ["RULE-PET-STD"],
                evidence_snippets,
                None
            )

    # OTHER / GENERAL
    return RuleEvaluationResult(
        AttentionLabelEnum.NO_ISSUE,
        ["General contractual clause with no specific consumer flag triggers identified."],
        ["RULE-GEN-01"],
        [],
        None
    )
