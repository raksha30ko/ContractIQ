from enum import Enum
from pydantic import BaseModel, Field


class CategoryEnum(str, Enum):
    TERMINATION = "Termination & Early Exit"
    PAYMENT_FEES = "Payment, Rent & Late Fees"
    SECURITY_DEPOSIT = "Security Deposits & Deductions"
    AUTO_RENEWAL = "Auto-Renewal & Holdover"
    REPAIRS_MAINTENANCE = "Repairs & Maintenance"
    LANDLORD_ENTRY = "Landlord Entry Rights"
    LIABILITY = "Liability & Indemnification"
    PETS_RULES = "Pets & General Rules"
    OTHER = "General Terms"

    # Backward compatibility alias for earlier sessions
    LIABILITY_ENTRY = "Liability & Indemnification"


class AttentionLabelEnum(str, Enum):
    REVIEW_CAREFULLY = "Review carefully"
    WORTH_CHECKING = "Worth checking"
    NO_ISSUE = "No issue detected by these checks"
    UNCERTAIN = "Uncertain / needs manual review"


class Clause(BaseModel):
    """Represents a discrete segmented clause in a contract."""
    clause_id: str
    index: int
    text: str
    page_number: int | None = None
    section_title: str | None = None
    char_start: int = 0
    char_end: int = 0

    # Classification & Evaluation
    category: CategoryEnum = CategoryEnum.OTHER
    category_confidence: float = 0.0
    attention_label: AttentionLabelEnum = AttentionLabelEnum.NO_ISSUE
    flag_reasons: list[str] = Field(default_factory=list)
    rule_ids: list[str] = Field(default_factory=list)
    evidence_snippets: list[str] = Field(default_factory=list)
    plain_explanation: str = ""
    counterparty_questions: list[str] = Field(default_factory=list)
    uncertainty_note: str | None = None

    # Multilingual / Localization Support
    language: str = "en"
    translated_category: str | None = None
    translated_label: str | None = None
    translated_explanation: str | None = None
    translated_questions: list[str] = Field(default_factory=list)
    translated_uncertainty_note: str | None = None


class DocumentMetadata(BaseModel):
    """Metadata regarding an uploaded contract."""
    session_id: str
    filename: str
    file_type: str
    file_size_bytes: int
    page_count: int
    created_at: str
    domain: str
    jurisdiction: str


class DocumentReview(BaseModel):
    """Aggregated contract review result."""
    metadata: DocumentMetadata
    clauses: list[Clause]
    flagged_review_carefully_count: int = 0
    flagged_worth_checking_count: int = 0
    no_issue_count: int = 0
    uncertain_count: int = 0
    total_clauses: int = 0


class Citation(BaseModel):
    """A citation back to a specific clause and location in the contract."""
    clause_id: str
    page_number: int | None = None
    section_title: str | None = None
    snippet: str


class QAResponse(BaseModel):
    """Grounded Q&A answer with strict citations or abstention."""
    query: str
    answer: str
    citations: list[Citation] = Field(default_factory=list)
    is_abstention: bool = False
    confidence_score: float = 0.0
    language: str = "en"
    translated_answer: str | None = None


# ---------------------------------------------------------------------------
# Lease Version Comparison Models
# ---------------------------------------------------------------------------

class ClauseDiffStatus(str, Enum):
    ADDED = "Added"
    REMOVED = "Removed"
    CHANGED = "Changed"
    UNCHANGED = "Unchanged"
    UNCERTAIN = "Uncertain match / needs verification"


class ClauseAlignment(BaseModel):
    """Represents an aligned clause pair between Version A and Version B."""
    alignment_id: str
    clause_a: Clause | None = None
    clause_b: Clause | None = None
    status: ClauseDiffStatus = ClauseDiffStatus.UNCHANGED
    similarity_score: float = 1.0
    is_uncertain: bool = False
    uncertainty_reason: str | None = None
    diff_html_a: str = ""
    diff_html_b: str = ""
    factual_summary: str = ""
    attention_change_summary: str | None = None
    language: str = "en"
    translated_status: str | None = None
    translated_factual_summary: str | None = None


class ComparisonSummary(BaseModel):
    """Tally of changes between two lease versions."""
    added_count: int = 0
    removed_count: int = 0
    changed_count: int = 0
    unchanged_count: int = 0
    uncertain_count: int = 0
    total_alignments: int = 0


class ComparisonResult(BaseModel):
    """Aggregated side-by-side comparison of two lease versions."""
    comparison_id: str
    doc_a: DocumentReview
    doc_b: DocumentReview
    alignments: list[ClauseAlignment]
    summary: ComparisonSummary
    created_at: str
