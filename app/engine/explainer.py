import re
from app.engine.models import CategoryEnum


def generate_explanation(category: CategoryEnum, text: str, flag_reasons: list[str]) -> str:
    """
    Generate a grounded, plain-language explanation of what the clause says.
    Strictly factual based on the actual text without inventing facts or legal conclusions.
    """
    text_lower = text.lower()

    if category == CategoryEnum.TERMINATION:
        notice_m = re.search(r"(\d{1,2})\s+days?['\s]+(?:written\s+)?notice", text_lower)
        notice_part = f"requires {notice_m.group(1)} days' advance written notice" if notice_m else "describes conditions required"
        penalty_m = re.search(r"(\d+)\s+months?['\s]+rent", text_lower)
        penalty_part = f" and specifies an early surrender fee of {penalty_m.group(1)} months' rent" if penalty_m else ""
        return (
            f"This clause governs ending the lease before the standard term finishes. "
            f"It {notice_part} to terminate{penalty_part}. "
            f"Review the exact notice delivery methods and fee calculations in the text."
        )

    elif category == CategoryEnum.PAYMENT_FEES:
        due_m = re.search(r"due\s+on\s+the\s+(\d{1,2}(?:st|nd|rd|th)?)", text_lower)
        due_part = f"states that rent is due on the {due_m.group(1)} of each month" if due_m else "sets forth the payment schedule"
        grace_m = re.search(r"(\d{1,2})\s+days?['\s]+grace\s+period", text_lower)
        grace_part = f" with a {grace_m.group(1)}-day grace period" if grace_m else ""
        fee_m = re.search(r"\$(\d+(?:\.\d{2})?)|\b(\d{1,2})%\b", text_lower)
        fee_part = f", assessing a late fee of {fee_m.group(0)}" if fee_m else ""
        return (
            f"This clause outlines your rent obligations. It {due_part}{grace_part}{fee_part} if payment is delayed. "
            f"Pay special attention to when the fee takes effect and acceptable payment methods."
        )

    elif category == CategoryEnum.SECURITY_DEPOSIT:
        deposit_m = re.search(r"\$(\d{1,4}(?:,\d{3})*(?:\.\d{2})?)", text_lower)
        amt_part = f" of {deposit_m.group(0)}" if deposit_m else ""
        days_m = re.search(r"(\d{1,3})\s+days?.*(?:return|refund)", text_lower)
        days_part = f"within {days_m.group(1)} days after move-out" if days_m else "after lease termination"
        return (
            f"This clause establishes the security deposit requirements{amt_part}. "
            f"It outlines that the deposit will be returned {days_part}, subject to deductions for damages "
            f"or unpaid sums. Review what cleaning or repair costs can be subtracted."
        )

    elif category == CategoryEnum.AUTO_RENEWAL:
        notice_m = re.search(r"(\d{2,3})\s+days?['\s]+notice", text_lower)
        notice_part = f"unless you provide written notice at least {notice_m.group(1)} days before expiration" if notice_m else "unless notice of non-renewal is provided"
        rollover_type = "another fixed term" if "year" in text_lower or "12 months" in text_lower else "a month-to-month tenancy"
        return (
            f"This clause specifies what happens when the initial lease term expires. "
            f"It indicates that the lease will automatically renew into {rollover_type} {notice_part}. "
            f"Take note of the exact deadline for notifying the landlord if you plan to move out."
        )

    elif category == CategoryEnum.REPAIRS_MAINTENANCE:
        deductible_m = re.search(r"\$(\d{2,3})\s+(?:deductible|service\s+fee|per\s+repair|copay)", text_lower)
        deductible_part = f" and notes a tenant repair fee/deductible of ${deductible_m.group(1)} per call" if deductible_m else ""
        return (
            f"This clause outlines maintenance duties and repair procedures{deductible_part}. "
            f"It distinguishes between landlord obligations (such as structural and heating systems) and tenant upkeep duties. "
            f"Review how maintenance requests must be submitted and whether repair service charges apply."
        )

    elif category == CategoryEnum.LANDLORD_ENTRY:
        entry_m = re.search(r"(\d{1,2})\s+hours?['\s]+(?:prior\s+)?notice", text_lower)
        entry_part = f"requires {entry_m.group(1)} hours' advance notice before non-emergency inspections" if entry_m else "specifies landlord access rights for routine inspections and repairs"
        return (
            f"This clause governs landlord entry and inspection rights. It {entry_part}. "
            f"Emergency access is typically permitted immediately without prior notice. Verify the permitted entry hours and notice delivery methods."
        )

    elif category == CategoryEnum.LIABILITY:
        ins_part = "It notes mandatory renter's liability insurance. " if "renter's insurance" in text_lower or "renters insurance" in text_lower else ""
        return (
            f"This clause defines risk allocation, indemnification, and property damage responsibilities. "
            f"{ins_part}Review whether landlord liability for property loss or damage is waived and what tenant insurance coverage is required."
        )

    elif category == CategoryEnum.PETS_RULES:
        pet_fee_m = re.search(r"\$(\d+)\s+(?:non-refundable\s+)?pet\s+fee", text_lower)
        pet_rent_m = re.search(r"\$(\d+)\s+(?:per\s+month|monthly)\s+pet\s+rent", text_lower)
        fee_notes = []
        if pet_fee_m:
            fee_notes.append(f"a ${pet_fee_m.group(1)} pet fee")
        if pet_rent_m:
            fee_notes.append(f"${pet_rent_m.group(1)}/month pet rent")
        fee_summary = f" (including {', '.join(fee_notes)})" if fee_notes else ""

        return (
            f"This clause sets forth pet permissions, community conduct rules, or building regulations{fee_summary}. "
            f"Review any animal weight or breed restrictions, required pet deposits, and community standards such as quiet hours or smoking bans."
        )

    elif category == CategoryEnum.LIABILITY_ENTRY:
        entry_m = re.search(r"(\d{1,2})\s+hours?['\s]+(?:prior\s+)?notice", text_lower)
        entry_part = f"requires {entry_m.group(1)} hours' advance notice before landlord inspections" if entry_m else "specifies landlord access rights for inspections and repairs"
        return (
            f"This clause defines landlord entry rights and property liability. It {entry_part} "
            f"(except during emergencies) and outlines responsibility for personal property damage or renter's insurance."
        )

    else:
        return (
            "This clause covers standard contractual operational terms. Review the verbatim text below "
            "to understand any obligations or covenants."
        )


def generate_counterparty_questions(category: CategoryEnum, flag_reasons: list[str]) -> list[str]:
    """
    Generate concrete questions the consumer can ask the counterparty (landlord/property manager)
    before signing, separating them from the factual analysis.
    """
    questions: list[str] = []

    if category == CategoryEnum.TERMINATION:
        questions.append("Under what specific circumstances (e.g., job relocation, medical reasons) can the early termination fee be reduced or waived?")
        questions.append("What is the required method for delivering notice to vacate (email, written letter, or certified mail)?")
        if any("penalty" in r.lower() or "forfeit" in r.lower() for r in flag_reasons):
            questions.append("If a replacement qualified tenant is found immediately, will the early termination penalty still be charged in full?")

    elif category == CategoryEnum.PAYMENT_FEES:
        questions.append("What payment methods are accepted without extra processing or convenience fees?")
        questions.append("Is the late fee triggered immediately at the end of the grace period or only after business hours on that date?")
        if any("daily" in r.lower() for r in flag_reasons):
            questions.append("Is there an overall cap on cumulative daily late charges?")

    elif category == CategoryEnum.SECURITY_DEPOSIT:
        questions.append("Is a pre-move-out joint walkthrough inspection offered to identify any repairs before final move-out?")
        questions.append("Will the security deposit be held in an interest-bearing escrow account, and will interest be credited?")
        if any("carpet" in r.lower() or "cleaning" in r.lower() for r in flag_reasons):
            questions.append("Will cleaning or carpet fees be deducted automatically, or only if documented damage beyond normal wear is found?")

    elif category == CategoryEnum.AUTO_RENEWAL:
        questions.append("Will a reminder notice be sent to the tenant prior to the auto-renewal deadline?")
        questions.append("If the lease transitions to month-to-month, what will the new monthly rental rate be?")

    elif category == CategoryEnum.REPAIRS_MAINTENANCE:
        questions.append("What is the exact procedure and guaranteed turnaround time for emergency repair requests (e.g., plumbing leaks or heating failures)?")
        questions.append("Is the tenant charged any service call fee, co-pay, or deductible when maintenance staff performs routine repairs?")
        questions.append("Who is responsible for routine filter replacements, smoke detector batteries, and appliance maintenance?")

    elif category == CategoryEnum.LANDLORD_ENTRY:
        questions.append("In non-emergency scenarios, what windows of time (e.g., standard business hours 9am-5pm) will inspections take place?")
        questions.append("What communication channel (email, text, or written letter on door) will management use to give advance notice before entering?")

    elif category == CategoryEnum.LIABILITY:
        questions.append("What specific minimum coverage limits are required for renter's liability and personal property insurance?")
        questions.append("Does the landlord require being listed as an 'additional interested party' or 'additional insured' on the renter's policy?")

    elif category == CategoryEnum.PETS_RULES:
        questions.append("Are assistance animals or emotional support animals exempt from pet deposits and monthly pet rent?")
        questions.append("Are there any restrictions regarding pet breed, weight, or maximum number of pets?")
        questions.append("Is any portion of the pet deposit refundable if no pet-related damage occurs upon move-out?")

    elif category == CategoryEnum.LIABILITY_ENTRY:
        questions.append("In non-emergency scenarios, what windows of time (e.g., standard business hours 9am-5pm) will inspections take place?")
        questions.append("What specific minimum coverage limits are required if renter's insurance is mandatory?")

    return questions
