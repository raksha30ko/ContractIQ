import re
from typing import NamedTuple
from app.engine.models import CategoryEnum


class MatchResult(NamedTuple):
    category: CategoryEnum
    confidence: float
    matched_keywords: list[str]


# Transparent keyword & pattern rules for Residential Lease consumer clauses
CATEGORY_PATTERNS: dict[CategoryEnum, dict[str, list[str] | list[re.Pattern]]] = {
    CategoryEnum.TERMINATION: {
        "keywords": [
            "terminate", "termination", "early termination", "notice to vacate", "default",
            "surrender", "breach of lease", "forfeit", "cancellation", "vacate the premises",
            "cure period", "right of re-entry", "eviction", "quit", "early termination fee"
        ],
        "patterns": [
            re.compile(r"\b(?:early\s+termination|surrender\s+of\s+premises|notice\s+to\s+vacate)\b", re.IGNORECASE),
            re.compile(r"\b(?:terminate\s+this\s+lease|landlord\s+may\s+terminate|tenant\s+may\s+terminate)\b", re.IGNORECASE),
            re.compile(r"\b\d+\s+days['\s]+written\s+notice\s+to\s+(?:vacate|terminate)\b", re.IGNORECASE),
        ],
    },
    CategoryEnum.PAYMENT_FEES: {
        "keywords": [
            "rent", "monthly rent", "payment", "late fee", "late charge", "grace period",
            "due on the", "returned check", "bounced check", "nsf fee", "delinquent",
            "interest on overdue", "utility payment", "prorated rent", "payment method"
        ],
        "patterns": [
            re.compile(r"\b(?:late\s+fee|late\s+charge|grace\s+period)\b", re.IGNORECASE),
            re.compile(r"\brent\s+is\s+due\s+on\s+the\b", re.IGNORECASE),
            re.compile(r"\$(?:\d{1,4}(?:,\d{3})*|\d+)(?:\.\d{2})?\s*(?:per\s+month|monthly|\/month)", re.IGNORECASE),
            re.compile(r"\b(?:returned\s+check|insufficient\s+funds)\b", re.IGNORECASE),
        ],
    },
    CategoryEnum.SECURITY_DEPOSIT: {
        "keywords": [
            "security deposit", "damage deposit", "deposit refund", "deduction from deposit",
            "normal wear and tear", "escrow", "interest-bearing", "cleaning fee",
            "itemized statement", "return of deposit", "holding deposit", "pet deposit"
        ],
        "patterns": [
            re.compile(r"\bsecurity\s+deposit\b", re.IGNORECASE),
            re.compile(r"\b(?:deposit\s+shall\s+be\s+returned|refund\s+of\s+(?:the\s+)?deposit)\b", re.IGNORECASE),
            re.compile(r"\b(?:deductions?\s+from\s+(?:the\s+)?deposit|itemized\s+statement)\b", re.IGNORECASE),
            re.compile(r"\bnormal\s+wear\s+and\s+tear\b", re.IGNORECASE),
        ],
    },
    CategoryEnum.AUTO_RENEWAL: {
        "keywords": [
            "renew", "renewal", "automatic renewal", "auto-renewal", "month-to-month", "extended term",
            "holdover", "holding over", "rollover", "extension of term", "consecutive term",
            "notice of non-renewal", "expiration of the term", "consecutive 12-month"
        ],
        "patterns": [
            re.compile(r"\b(?:automatically\s+renew|automatic\s+renewal|rollover)\b", re.IGNORECASE),
            re.compile(r"\b(?:month-to-month\s+tenancy|holding\s+over|holdover\s+rent)\b", re.IGNORECASE),
            re.compile(r"\bnotice\s+of\s+(?:non-renewal|intent\s+not\s+to\s+renew)\b", re.IGNORECASE),
        ],
    },
    CategoryEnum.REPAIRS_MAINTENANCE: {
        "keywords": [
            "repair", "repairs", "maintenance", "maintain", "work order", "habitability",
            "plumbing", "appliances", "air conditioning", "hvac", "heating", "infestation",
            "pest control", "smoke detector", "carbon monoxide", "good repair", "clean and sanitary"
        ],
        "patterns": [
            re.compile(r"\b(?:routine\s+maintenance|maintenance\s+requests?|request\s+repairs?)\b", re.IGNORECASE),
            re.compile(r"\b(?:keep\s+the\s+premises\s+in\s+good\s+repair|responsible\s+for\s+(?:all\s+)?repairs)\b", re.IGNORECASE),
            re.compile(r"\b(?:landlord\s+shall\s+maintain|tenant\s+shall\s+maintain)\b", re.IGNORECASE),
            re.compile(r"\b(?:plumbing|electrical|heating|air\s+conditioning|hvac)\s+(?:systems?|appliances?)\b", re.IGNORECASE),
        ],
    },
    CategoryEnum.LANDLORD_ENTRY: {
        "keywords": [
            "landlord entry", "right of entry", "entry rights", "access to premises", "inspection",
            "inspect the premises", "24 hours notice", "emergency access", "advance notice of entry",
            "reasonable hours", "entry by landlord", "exhibit the premises", "prospective tenants",
            "enter", "entry", "inspect", "access", "notice to inspect", "notice to enter"
        ],
        "patterns": [
            re.compile(r"\b(?:landlord(?:'s)?\s+entry|right\s+of\s+entry|access\s+to\s+premises|enter\s+(?:the\s+)?premises)\b", re.IGNORECASE),
            re.compile(r"\b\d+\s+hours['\s]+(?:prior\s+)?(?:written\s+)?notice\b", re.IGNORECASE),
            re.compile(r"\b(?:inspect(?:ion)?\s+(?:the\s+)?premises|routine\s+inspections?|emergency\s+entry)\b", re.IGNORECASE),
            re.compile(r"\b(?:reasonable\s+times|business\s+hours)\s+to\s+(?:inspect|exhibit)\b", re.IGNORECASE),
        ],
    },
    CategoryEnum.LIABILITY: {
        "keywords": [
            "indemnify", "indemnification", "hold harmless", "liability", "limitation of liability",
            "renter's insurance", "renters insurance", "negligence", "injury", "personal property damage",
            "theft", "waive liability", "insurance policy", "property damage"
        ],
        "patterns": [
            re.compile(r"\b(?:indemnify|hold\s+harmless|tenant\s+agrees\s+to\s+hold\s+harmless)\b", re.IGNORECASE),
            re.compile(r"\b(?:renter['’]s\s+insurance|liability\s+insurance\s+policy)\b", re.IGNORECASE),
            re.compile(r"\b(?:landlord\s+shall\s+not\s+be\s+liable|limitation\s+of\s+liability)\b", re.IGNORECASE),
            re.compile(r"\b(?:damage\s+to\s+personal\s+property|injury\s+to\s+persons?)\b", re.IGNORECASE),
        ],
    },
    CategoryEnum.PETS_RULES: {
        "keywords": [
            "pet", "pets", "dog", "cat", "animal", "pet deposit", "pet rent", "pet fee",
            "breed restrictions", "assistance animal", "service animal", "quiet hours",
            "noise regulations", "house rules", "prohibited pets", "smoking", "no smoking", "nuisance"
        ],
        "patterns": [
            re.compile(r"\b(?:pet\s+deposit|pet\s+fee|monthly\s+pet\s+rent|pet\s+policy)\b", re.IGNORECASE),
            re.compile(r"\b(?:no\s+pets\s+(?:shall\s+be\s+)?allowed|pets\s+are\s+strictly\s+prohibited|pets\s+permitted)\b", re.IGNORECASE),
            re.compile(r"\b(?:service\s+animals?|assistance\s+animals?|support\s+animals?)\b", re.IGNORECASE),
            re.compile(r"\b(?:quiet\s+hours|house\s+rules|smoking\s+is\s+prohibited|no\s+smoking)\b", re.IGNORECASE),
        ],
    },
}


def classify_clause(text: str, section_title: str = "") -> MatchResult:
    """
    Classify a clause text into one of the 5 core categories or OTHER.
    Uses transparent scoring based on section titles, exact regexes, and domain keywords.
    """
    combined_content = f"{section_title} {text}".lower()
    best_category = CategoryEnum.OTHER
    highest_score = 0.0
    best_matches: list[str] = []

    for category, spec in CATEGORY_PATTERNS.items():
        score = 0.0
        matches: list[str] = []

        # 1. Section Title boost
        title_lower = section_title.lower()
        if category == CategoryEnum.TERMINATION and any(t in title_lower for t in ["terminat", "default", "vacat", "surrender"]):
            score += 3.0
            matches.append("title:termination")
        elif category == CategoryEnum.PAYMENT_FEES and any(t in title_lower for t in ["rent", "payment", "late", "fee"]):
            score += 3.0
            matches.append("title:payment")
        elif category == CategoryEnum.SECURITY_DEPOSIT and any(t in title_lower for t in ["security", "deposit"]):
            score += 3.5
            matches.append("title:deposit")
        elif category == CategoryEnum.AUTO_RENEWAL and any(t in title_lower for t in ["renew", "holdover", "rollover", "extension"]):
            score += 3.0
            matches.append("title:renewal")
        elif category == CategoryEnum.REPAIRS_MAINTENANCE and any(t in title_lower for t in ["repair", "maintenan", "habitability"]):
            score += 3.5
            matches.append("title:repairs")
        elif category == CategoryEnum.LANDLORD_ENTRY and any(t in title_lower for t in ["entry", "access", "inspection"]):
            score += 3.5
            matches.append("title:entry")
        elif category == CategoryEnum.LIABILITY and any(t in title_lower for t in ["liabilit", "indemn", "insurance", "hold harmless"]):
            score += 3.5
            matches.append("title:liability")
        elif category == CategoryEnum.PETS_RULES and any(t in title_lower for t in ["pet", "animal", "rule", "conduct", "noise", "smoking"]):
            score += 3.5
            matches.append("title:pets_rules")

        # 2. Regex pattern matches (high weight)
        patterns = spec["patterns"]
        for p in patterns:
            found = p.findall(text)
            if found:
                score += 3.0 * len(found)
                matches.extend([f"pattern:'{f if isinstance(f, str) else f[0]}'" for f in found[:2]])

        # 3. Keyword matches
        keywords = spec["keywords"]
        for kw in keywords:
            # Word boundary check for keywords
            kw_pattern = rf"\b{re.escape(kw)}\b"
            hits = len(re.findall(kw_pattern, combined_content))
            if hits > 0:
                score += 0.8 * min(hits, 3)
                matches.append(f"kw:'{kw}'")

        if score > highest_score:
            highest_score = score
            best_category = category
            best_matches = matches

    # Normalize confidence into [0.0, 1.0]
    # Score of >= 4.0 indicates strong certainty
    confidence = min(round(highest_score / 6.0, 2), 1.0) if highest_score > 0 else 0.0

    if highest_score < 1.5:
        return MatchResult(CategoryEnum.OTHER, confidence=0.0, matched_keywords=[])

    return MatchResult(best_category, confidence=confidence, matched_keywords=best_matches[:5])
