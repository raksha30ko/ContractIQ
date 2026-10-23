import difflib
import html
import re
from datetime import datetime, timezone
import uuid
from app.engine.models import (
    Clause,
    ClauseAlignment,
    ClauseDiffStatus,
    ComparisonResult,
    ComparisonSummary,
    DocumentReview,
)


def clean_title(title: str | None) -> str:
    """Normalize a section title for fuzzy comparison."""
    if not title:
        return ""
    # Strip common section prefixes
    cleaned = re.sub(r"^(?:SECTION|ARTICLE|CLAUSE|PARAGRAPH|\d+[\.\)]?)\s*", "", title, flags=re.IGNORECASE)
    cleaned = re.sub(r"[^\w\s]", " ", cleaned).lower()
    return " ".join(cleaned.split())


def compute_clause_similarity(ca: Clause, cb: Clause) -> tuple[float, float, float]:
    """
    Compute text, title, and combined similarity score between two clauses.
    Returns (combined_score, text_similarity, title_similarity).
    """
    text_sim = difflib.SequenceMatcher(None, ca.text.strip(), cb.text.strip()).ratio()

    title_a = clean_title(ca.section_title)
    title_b = clean_title(cb.section_title)
    if title_a and title_b:
        title_sim = difflib.SequenceMatcher(None, title_a, title_b).ratio()
    elif not title_a and not title_b:
        title_sim = 1.0
    else:
        title_sim = 0.2

    cat_sim = 1.0 if ca.category == cb.category else 0.0

    combined = (0.50 * text_sim) + (0.35 * title_sim) + (0.15 * cat_sim)
    return round(combined, 4), round(text_sim, 4), round(title_sim, 4)


def generate_word_diff_html(text_a: str, text_b: str) -> tuple[str, str]:
    """
    Generate side-by-side HTML word diffs for two text strings.
    Escapes HTML entities to prevent XSS.
    Returns (html_a_with_deletions, html_b_with_additions).
    """
    words_a = re.findall(r"\S+|\s+", text_a)
    words_b = re.findall(r"\S+|\s+", text_b)

    matcher = difflib.SequenceMatcher(None, words_a, words_b)
    html_a_parts: list[str] = []
    html_b_parts: list[str] = []

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        slice_a = "".join(words_a[i1:i2])
        slice_b = "".join(words_b[j1:j2])

        if tag == "equal":
            html_a_parts.append(html.escape(slice_a))
            html_b_parts.append(html.escape(slice_b))
        elif tag == "replace":
            html_a_parts.append(f'<del class="diff-del">{html.escape(slice_a)}</del>')
            html_b_parts.append(f'<ins class="diff-add">{html.escape(slice_b)}</ins>')
        elif tag == "delete":
            html_a_parts.append(f'<del class="diff-del">{html.escape(slice_a)}</del>')
        elif tag == "insert":
            html_b_parts.append(f'<ins class="diff-add">{html.escape(slice_b)}</ins>')

    return "".join(html_a_parts), "".join(html_b_parts)


def describe_factual_changes(ca: Clause, cb: Clause) -> str:
    """
    Generate an objective, factual description of changes between two clauses.
    Strictly avoids legal conclusions, enforceability claims, or subjective risk scoring.
    """
    a_lower = ca.text.lower()
    b_lower = cb.text.lower()
    descriptions: list[str] = []

    # 1. Rent amounts
    rent_a = re.search(r"\$(\d{1,4}(?:,\d{3})*(?:\.\d{2})?)", ca.text)
    rent_b = re.search(r"\$(\d{1,4}(?:,\d{3})*(?:\.\d{2})?)", cb.text)
    if "rent" in a_lower and "rent" in b_lower and rent_a and rent_b and rent_a.group(0) != rent_b.group(0):
        descriptions.append(f"Stated amount changed from {rent_a.group(0)} to {rent_b.group(0)}.")

    # 2. Late fees (fixed or percentage)
    late_pct_a = re.search(r"(\d{1,2})%\s+(?:of|as)?\s+(?:the\s+)?(?:monthly\s+)?rent", a_lower)
    late_pct_b = re.search(r"(\d{1,2})%\s+(?:of|as)?\s+(?:the\s+)?(?:monthly\s+)?rent", b_lower)
    if late_pct_a and late_pct_b and late_pct_a.group(1) != late_pct_b.group(1):
        descriptions.append(f"Late fee percentage changed from {late_pct_a.group(1)}% to {late_pct_b.group(1)}%.")

    late_fixed_a = re.search(r"\$(\d{2,4})\s+late\s+(?:fee|charge)", a_lower)
    late_fixed_b = re.search(r"\$(\d{2,4})\s+late\s+(?:fee|charge)", b_lower)
    if late_fixed_a and late_fixed_b and late_fixed_a.group(1) != late_fixed_b.group(1):
        descriptions.append(f"Fixed late fee changed from ${late_fixed_a.group(1)} to ${late_fixed_b.group(1)}.")

    # Daily compounding fee
    if "day" in b_lower and ("$10" in b_lower or "$20" in b_lower) and "day" not in a_lower:
        descriptions.append("Added recurring daily late charge.")

    # 3. Grace periods
    grace_a = re.search(r"(\d{1,2})\s+days?['\s]+grace\s+period", a_lower)
    grace_b = re.search(r"(\d{1,2})\s+days?['\s]+grace\s+period", b_lower)
    if grace_a and grace_b and grace_a.group(1) != grace_b.group(1):
        descriptions.append(f"Grace period changed from {grace_a.group(1)} days to {grace_b.group(1)} days.")
    elif grace_a and not grace_b and ("no grace period" in b_lower or "late on the 2nd" in b_lower):
        descriptions.append(f"Grace period of {grace_a.group(1)} days was removed in Version B.")

    # 4. Notice to vacate / termination notice
    notice_a = re.search(r"(\d{1,2})\s+days?['\s]+(?:written\s+)?notice", a_lower)
    notice_b = re.search(r"(\d{1,2})\s+days?['\s]+(?:written\s+)?notice", b_lower)
    if notice_a and notice_b and notice_a.group(1) != notice_b.group(1):
        descriptions.append(f"Notice requirement changed from {notice_a.group(1)} days to {notice_b.group(1)} days.")

    # 5. Early termination penalty
    pen_a = re.search(r"(\d+)\s+months?['\s]+rent", a_lower)
    pen_b = re.search(r"(\d+)\s+months?['\s]+rent", b_lower)
    if pen_a and pen_b and pen_a.group(1) != pen_b.group(1):
        descriptions.append(f"Early termination fee changed from {pen_a.group(1)} months' rent to {pen_b.group(1)} months' rent.")
    elif not pen_a and pen_b:
        descriptions.append(f"Added early termination penalty of {pen_b.group(1)} months' rent.")

    # Deposit forfeiture on early exit
    if "forfeit" in b_lower and "forfeit" not in a_lower:
        descriptions.append("Added provision specifying forfeiture of security deposit upon early termination.")

    # 6. Deposit return timeline
    ret_a = re.search(r"(\d{1,3})\s+days?.*(?:return|refund)", a_lower)
    ret_b = re.search(r"(\d{1,3})\s+days?.*(?:return|refund)", b_lower)
    if ret_a and ret_b and ret_a.group(1) != ret_b.group(1):
        descriptions.append(f"Deposit return window changed from {ret_a.group(1)} days to {ret_b.group(1)} days.")

    # Wear and tear deductions
    if "normal wear and tear" in b_lower and "deduct" in b_lower and "normal wear and tear" not in a_lower:
        descriptions.append("Added clause allowing deductions for normal wear and tear.")

    # 7. Renewal terms
    if "consecutive 12" in b_lower or "additional 12" in b_lower or "additional year" in b_lower:
        if "month-to-month" in a_lower:
            descriptions.append("Renewal changed from month-to-month tenancy to an automatic 12-month extension.")

    # 8. Entry notice hours
    entry_a = re.search(r"(\d{1,2})\s+hours?['\s]+(?:prior\s+)?notice", a_lower)
    entry_b = re.search(r"(\d{1,2})\s+hours?['\s]+(?:prior\s+)?notice", b_lower)
    if entry_a and entry_b and entry_a.group(1) != entry_b.group(1):
        descriptions.append(f"Landlord advance entry notice changed from {entry_a.group(1)} hours to {entry_b.group(1)} hours.")

    # 9. Maintenance / repair fees
    rep_a = re.search(r"\$(\d{2,3})\s+(?:deductible|service\s+fee|per\s+repair)", a_lower)
    rep_b = re.search(r"\$(\d{2,3})\s+(?:deductible|service\s+fee|per\s+repair)", b_lower)
    if not rep_a and rep_b:
        descriptions.append(f"Added tenant maintenance fee of ${rep_b.group(1)} per repair call.")
    elif rep_a and rep_b and rep_a.group(1) != rep_b.group(1):
        descriptions.append(f"Maintenance fee changed from ${rep_a.group(1)} to ${rep_b.group(1)} per call.")

    # 10. Pet fees / policies
    if "pet" in b_lower and "pet" not in a_lower:
        descriptions.append("Added pet policy provision.")
    pet_fee_b = re.search(r"\$(\d+)\s+(?:non-refundable\s+)?pet\s+fee", b_lower)
    if pet_fee_b and "pet fee" not in a_lower:
        descriptions.append(f"Added pet fee of ${pet_fee_b.group(1)}.")

    # Fallback if no specific numerical parameters fired
    if not descriptions:
        words_a = len(ca.text.split())
        words_b = len(cb.text.split())
        diff_count = abs(words_b - words_a)
        descriptions.append(f"Clause text wording revised (length changed by {diff_count} words).")

    return " ".join(descriptions)


def compare_attention_labels(ca: Clause, cb: Clause) -> str:
    """Describe how ContractIQ attention checks differ between Version A and Version B."""
    if ca.attention_label == cb.attention_label:
        return f"Attention label unchanged: '{ca.attention_label.value}'."

    return (
        f"Attention label changed from '{ca.attention_label.value}' in Version A "
        f"to '{cb.attention_label.value}' in Version B."
    )


def align_lease_versions(doc_a: DocumentReview, doc_b: DocumentReview) -> ComparisonResult:
    """
    Align clauses from Version A and Version B using bipartite similarity matching,
    detect changes, generate side-by-side word diffs, and produce factual descriptions.
    """
    clauses_a = doc_a.clauses
    clauses_b = doc_b.clauses

    # 1. Compute pairwise similarity matrix
    pair_scores: list[tuple[float, float, float, int, int]] = []
    for i, ca in enumerate(clauses_a):
        for j, cb in enumerate(clauses_b):
            comb, text_s, title_s = compute_clause_similarity(ca, cb)
            pair_scores.append((comb, text_s, title_s, i, j))

    # Sort descending by combined score
    pair_scores.sort(key=lambda x: x[0], reverse=True)

    matched_a: set[int] = set()
    matched_b: set[int] = set()
    alignments: list[ClauseAlignment] = []
    align_counter = 1

    # 2. Greedy bipartite matching
    for comb, text_s, title_s, i, j in pair_scores:
        if i in matched_a or j in matched_b:
            continue

        # Match threshold: require at least moderate text or high title match
        if comb >= 0.35 and (text_s >= 0.20 or title_s >= 0.60):
            matched_a.add(i)
            matched_b.add(j)

            ca = clauses_a[i]
            cb = clauses_b[j]

            # Determine diff status and uncertainty
            if text_s >= 0.98:
                status = ClauseDiffStatus.UNCHANGED
                is_uncertain = False
                uncertainty_reason = None
                diff_a = html.escape(ca.text)
                diff_b = html.escape(cb.text)
                factual = "Identical or near-identical text."
            else:
                diff_a, diff_b = generate_word_diff_html(ca.text, cb.text)
                factual = describe_factual_changes(ca, cb)

                # Check if alignment is uncertain
                if comb < 0.55 or (title_s < 0.40 and text_s < 0.45):
                    status = ClauseDiffStatus.UNCERTAIN
                    is_uncertain = True
                    uncertainty_reason = (
                        f"Moderate match confidence ({comb:.0%}) with differing section titles "
                        f"('{ca.section_title}' vs '{cb.section_title}'). Please verify if these clauses correspond."
                    )
                else:
                    status = ClauseDiffStatus.CHANGED
                    is_uncertain = False
                    uncertainty_reason = None

            attention_summary = compare_attention_labels(ca, cb)

            alignments.append(
                ClauseAlignment(
                    alignment_id=f"align-{align_counter:03d}",
                    clause_a=ca,
                    clause_b=cb,
                    status=status,
                    similarity_score=comb,
                    is_uncertain=is_uncertain,
                    uncertainty_reason=uncertainty_reason,
                    diff_html_a=diff_a,
                    diff_html_b=diff_b,
                    factual_summary=factual,
                    attention_change_summary=attention_summary,
                )
            )
            align_counter += 1

    # 3. Add unmatched clauses from A as REMOVED
    for i, ca in enumerate(clauses_a):
        if i not in matched_a:
            alignments.append(
                ClauseAlignment(
                    alignment_id=f"align-{align_counter:03d}",
                    clause_a=ca,
                    clause_b=None,
                    status=ClauseDiffStatus.REMOVED,
                    similarity_score=0.0,
                    is_uncertain=False,
                    diff_html_a=f'<del class="diff-del">{html.escape(ca.text)}</del>',
                    diff_html_b="",
                    factual_summary=f"Clause '{ca.section_title or ca.clause_id}' present in Version A was removed in Version B.",
                    attention_change_summary=f"Version A check was '{ca.attention_label.value}'. Provision absent in Version B.",
                )
            )
            align_counter += 1

    # 4. Add unmatched clauses from B as ADDED
    for j, cb in enumerate(clauses_b):
        if j not in matched_b:
            alignments.append(
                ClauseAlignment(
                    alignment_id=f"align-{align_counter:03d}",
                    clause_a=None,
                    clause_b=cb,
                    status=ClauseDiffStatus.ADDED,
                    similarity_score=0.0,
                    is_uncertain=False,
                    diff_html_a="",
                    diff_html_b=f'<ins class="diff-add">{html.escape(cb.text)}</ins>',
                    factual_summary=f"New clause '{cb.section_title or cb.clause_id}' was added in Version B.",
                    attention_change_summary=f"Version B attention check: '{cb.attention_label.value}'.",
                )
            )
            align_counter += 1

    # Order alignments by appearance in Version A, then newly added from Version B
    def sort_key(a: ClauseAlignment) -> tuple[int, int]:
        idx_a = a.clause_a.index if a.clause_a else 9999
        idx_b = a.clause_b.index if a.clause_b else 9999
        return (idx_a, idx_b)

    alignments.sort(key=sort_key)

    # Renumber alignment IDs cleanly
    for idx, a in enumerate(alignments, start=1):
        a.alignment_id = f"align-{idx:03d}"

    # Calculate summary counts
    added = sum(1 for a in alignments if a.status == ClauseDiffStatus.ADDED)
    removed = sum(1 for a in alignments if a.status == ClauseDiffStatus.REMOVED)
    changed = sum(1 for a in alignments if a.status == ClauseDiffStatus.CHANGED)
    unchanged = sum(1 for a in alignments if a.status == ClauseDiffStatus.UNCHANGED)
    uncertain = sum(1 for a in alignments if a.is_uncertain)

    summary = ComparisonSummary(
        added_count=added,
        removed_count=removed,
        changed_count=changed,
        unchanged_count=unchanged,
        uncertain_count=uncertain,
        total_alignments=len(alignments),
    )

    comparison_id = str(uuid.uuid4())
    return ComparisonResult(
        comparison_id=comparison_id,
        doc_a=doc_a,
        doc_b=doc_b,
        alignments=alignments,
        summary=summary,
        created_at=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
    )


def remap_comparison_alignment(
    comparison: ComparisonResult,
    alignment_id: str,
    target_clause_b_id: str | None
) -> ComparisonResult:
    """
    Allow users to inspect and correct an uncertain clause alignment.
    Re-pairs clause_a with a specified clause_b from doc_b, or decouples into separate added/removed.
    """
    target_align = None
    for a in comparison.alignments:
        if a.alignment_id == alignment_id:
            target_align = a
            break

    if not target_align or not target_align.clause_a:
        return comparison

    ca = target_align.clause_a

    if not target_clause_b_id or target_clause_b_id == "none":
        # Decouple: ca becomes REMOVED, old cb (if any) becomes ADDED
        old_cb = target_align.clause_b
        target_align.clause_b = None
        target_align.status = ClauseDiffStatus.REMOVED
        target_align.is_uncertain = False
        target_align.uncertainty_reason = None
        target_align.diff_html_a = f'<del class="diff-del">{html.escape(ca.text)}</del>'
        target_align.diff_html_b = ""
        target_align.factual_summary = f"Clause '{ca.section_title or ca.clause_id}' marked as removed in Version B."
        target_align.attention_change_summary = f"Version A check was '{ca.attention_label.value}'. Provision absent in Version B."

        if old_cb:
            new_align_id = f"align-{len(comparison.alignments) + 1:03d}"
            comparison.alignments.append(
                ClauseAlignment(
                    alignment_id=new_align_id,
                    clause_a=None,
                    clause_b=old_cb,
                    status=ClauseDiffStatus.ADDED,
                    similarity_score=0.0,
                    is_uncertain=False,
                    diff_html_a="",
                    diff_html_b=f'<ins class="diff-add">{html.escape(old_cb.text)}</ins>',
                    factual_summary=f"Clause '{old_cb.section_title or old_cb.clause_id}' marked as newly added in Version B.",
                    attention_change_summary=f"Version B check: '{old_cb.attention_label.value}'.",
                )
            )
    else:
        # Find cb in doc_b
        cb_match = next((c for c in comparison.doc_b.clauses if c.clause_id == target_clause_b_id), None)
        if cb_match:
            # If cb was already paired in another alignment, decouple that alignment
            for other_a in comparison.alignments:
                if other_a.alignment_id != alignment_id and other_a.clause_b and other_a.clause_b.clause_id == target_clause_b_id:
                    other_a.clause_b = None
                    other_a.status = ClauseDiffStatus.REMOVED if other_a.clause_a else ClauseDiffStatus.UNCHANGED
                    if other_a.clause_a:
                        other_a.diff_html_a = f'<del class="diff-del">{html.escape(other_a.clause_a.text)}</del>'
                        other_a.diff_html_b = ""

            target_align.clause_b = cb_match
            comb, text_s, _ = compute_clause_similarity(ca, cb_match)
            target_align.similarity_score = comb
            target_align.is_uncertain = False
            target_align.uncertainty_reason = None

            if text_s >= 0.98:
                target_align.status = ClauseDiffStatus.UNCHANGED
                target_align.diff_html_a = html.escape(ca.text)
                target_align.diff_html_b = html.escape(cb_match.text)
                target_align.factual_summary = "Identical or near-identical text."
            else:
                target_align.status = ClauseDiffStatus.CHANGED
                diff_a, diff_b = generate_word_diff_html(ca.text, cb_match.text)
                target_align.diff_html_a = diff_a
                target_align.diff_html_b = diff_b
                target_align.factual_summary = describe_factual_changes(ca, cb_match)

            target_align.attention_change_summary = compare_attention_labels(ca, cb_match)

    # Recount summary
    comparison.summary.added_count = sum(1 for a in comparison.alignments if a.status == ClauseDiffStatus.ADDED)
    comparison.summary.removed_count = sum(1 for a in comparison.alignments if a.status == ClauseDiffStatus.REMOVED)
    comparison.summary.changed_count = sum(1 for a in comparison.alignments if a.status == ClauseDiffStatus.CHANGED)
    comparison.summary.unchanged_count = sum(1 for a in comparison.alignments if a.status == ClauseDiffStatus.UNCHANGED)
    comparison.summary.uncertain_count = sum(1 for a in comparison.alignments if a.is_uncertain)
    comparison.summary.total_alignments = len(comparison.alignments)

    return comparison
