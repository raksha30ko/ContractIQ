import re
from rank_bm25 import BM25Okapi
from app.engine.models import Citation, Clause, QAResponse


def stem_token(token: str) -> str:
    """Lightweight rule-based suffix stemming for robust lexical matching."""
    t = token.lower()
    if len(t) <= 3:
        return t
    for suffix, replacement in [
        ("ations", ""),
        ("ation", ""),
        ("itions", ""),
        ("ition", ""),
        ("ments", ""),
        ("ment", ""),
        ("ingly", ""),
        ("ings", ""),
        ("ing", ""),
        ("ied", "y"),
        ("ies", "y"),
        ("sses", "ss"),
        ("xes", "x"),
        ("ches", "ch"),
        ("shes", "sh"),
        ("es", ""),
        ("ed", ""),
        ("al", ""),
        ("s", ""),
    ]:
        if t.endswith(suffix) and len(t) - len(suffix) >= 3:
            return t[: -len(suffix)] + replacement
    return t


def tokenize(text: str) -> list[str]:
    """Simple alphanumeric tokenizer with stopwords and stemming for BM25 and keyword search."""
    # Normalize hyphens to spaces to handle compounds like auto-renewal -> auto renewal
    normalized = text.replace("-", " ")
    tokens = re.findall(r"\b[a-zA-Z0-9$%\.]+\b", normalized.lower())
    # Exclude common stopwords and frequent boilerplate function words
    stopwords = {
        "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
        "of", "with", "by", "from", "as", "is", "are", "was", "were", "be",
        "been", "being", "have", "has", "had", "do", "does", "did", "this",
        "that", "these", "those", "it", "its", "what", "how", "when", "where",
        "who", "which", "can", "could", "should", "would", "will", "i", "you",
        "such", "shall", "may", "any", "all", "each", "every", "both", "either",
        "under", "above", "below", "other", "thereof", "herein", "hereto", "hereby",
        "including", "included", "agreement", "lease", "contract", "section", "clause",
        "provision", "provisions", "many", "much", "require", "required", "requirement",
        "requirements", "need", "needed", "needs"
    }
    return [stem_token(t) for t in tokens if t not in stopwords and len(t) > 1]


def extract_best_sentences(clause_text: str, query_tokens: set[str], max_sentences: int = 3) -> str:
    """
    Extract the most relevant sentences from a clause based on query token matches.
    """
    raw_sentences = re.split(r"(?<=[.!?])\s+", clause_text)
    scored_sentences: list[tuple[float, str]] = []

    for s in raw_sentences:
        s_clean = s.strip()
        if len(s_clean) < 10:
            continue
        s_tokens = set(tokenize(s_clean))
        overlap = len(query_tokens.intersection(s_tokens))
        if overlap > 0:
            scored_sentences.append((overlap, s_clean))

    if not scored_sentences:
        # Fall back to first 2 sentences
        return " ".join(raw_sentences[:2])

    # Sort by overlap descending
    scored_sentences.sort(key=lambda x: x[0], reverse=True)
    selected = [s[1] for s in scored_sentences[:max_sentences]]
    return " ".join(selected)


class GroundedQAEngine:
    """
    Evidence-grounded Question Answering engine with strict citation enforcement
    and verifiable abstention on out-of-scope or unanswerable queries.
    """

    def __init__(self, clauses: list[Clause]):
        self.clauses = [c for c in clauses if c.text.strip()]
        self.corpus_tokens = [tokenize(f"{c.section_title or ''} {c.text}") for c in self.clauses]
        if any(self.corpus_tokens):
            self.bm25 = BM25Okapi(self.corpus_tokens)
        else:
            self.bm25 = None

    def answer_question(self, query: str, lang: str = "en") -> QAResponse:
        """
        Process user query, search indexed clauses, and produce a grounded answer with citations
        or abstain if unsupported. Supports cross-lingual Spanish queries.
        """
        from app.engine.multilingual import localize_qa_response, normalize_cross_lingual_query

        clean_query = query.strip()
        if not clean_query:
            resp = QAResponse(
                query=query,
                answer="Please enter a question about the uploaded contract.",
                is_abstention=True,
                confidence_score=0.0,
                language=lang,
            )
            return localize_qa_response(resp, lang)

        # Cross-lingual expansion if query is in Spanish
        augmented_query = normalize_cross_lingual_query(clean_query)
        q_tokens = tokenize(augmented_query)
        if not q_tokens or not self.bm25 or not self.clauses:
            resp = QAResponse(
                query=query,
                answer=(
                    "This question cannot be determined from the provided document text. "
                    "The contract does not contain sufficient evidence or terms related to this query."
                ),
                is_abstention=True,
                confidence_score=0.0,
                language=lang,
            )
            return localize_qa_response(resp, lang)

        # Retrieve scores using BM25
        scores = self.bm25.get_scores(q_tokens)
        scored_pairs = list(zip(scores, self.clauses))
        scored_pairs.sort(key=lambda x: x[0], reverse=True)

        top_score, top_clause = scored_pairs[0]
        q_token_set = set(q_tokens)

        # Check keyword presence in top clause
        clause_tokens = set(tokenize(f"{top_clause.section_title or ''} {top_clause.text}"))
        token_overlap = q_token_set.intersection(clause_tokens)

        # Strict Abstention Threshold:
        overlap_ratio = len(token_overlap) / len(q_token_set) if q_token_set else 0.0
        has_strong_score = top_score >= 2.2 and len(token_overlap) >= 1
        has_sufficient_overlap = (len(token_overlap) >= 2 or (overlap_ratio >= 0.50 and len(token_overlap) >= 1)) and top_score >= 0.80

        if not (has_strong_score or has_sufficient_overlap):
            resp = QAResponse(
                query=query,
                answer=(
                    "This question cannot be determined from the provided document text. "
                    "The uploaded contract does not contain provisions or explicit terms addressing this topic."
                ),
                citations=[],
                is_abstention=True,
                confidence_score=round(float(top_score), 2),
                language=lang,
            )
            return localize_qa_response(resp, lang)

        # Prepare Citations (Top 1 or 2 matching clauses if second has high score)
        citations: list[Citation] = []
        matching_clauses: list[Clause] = [top_clause]

        if len(scored_pairs) > 1 and scored_pairs[1][0] >= top_score * 0.75 and scored_pairs[1][0] > 2.5:
            matching_clauses.append(scored_pairs[1][1])

        for c in matching_clauses:
            snippet = extract_best_sentences(c.text, q_token_set, max_sentences=2)
            citations.append(
                Citation(
                    clause_id=c.clause_id,
                    page_number=c.page_number,
                    section_title=c.section_title,
                    snippet=snippet,
                )
            )

        # Synthesize grounded answer
        grounded_statements: list[str] = []
        for c in matching_clauses:
            loc_str = f"Clause {c.clause_id} (Page {c.page_number or 1}, '{c.section_title or 'Section'}')"
            best_snippet = extract_best_sentences(c.text, q_token_set, max_sentences=2)
            grounded_statements.append(
                f"According to {loc_str}, the contract specifies:\n> \"{best_snippet}\""
            )

        answer_body = "\n\n".join(grounded_statements)
        disclaimer = "\n\n*Note: This information is extracted directly from the contract text for educational purposes and is not legal advice.*"
        full_answer = f"{answer_body}{disclaimer}"

        resp = QAResponse(
            query=query,
            answer=full_answer,
            citations=citations,
            is_abstention=False,
            confidence_score=round(float(top_score), 2),
            language=lang,
        )
        return localize_qa_response(resp, lang)
