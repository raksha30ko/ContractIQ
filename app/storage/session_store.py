import json
import shutil
import time
from pathlib import Path
from app.config import settings
from app.core.exceptions import SessionNotFoundError
from app.core.logging import log_event
from app.core.security import get_session_dir
from app.engine.models import Clause, ComparisonResult, DocumentReview


class SessionStore:
    """
    Manages local temporary session lifecycle and document privacy.
    Ensures immediate and permanent deletion upon user request or TTL expiration.
    Supports both single contract reviews and dual-contract comparison sessions.
    """

    def __init__(self, storage_dir: Path | None = None):
        self.storage_dir = storage_dir or settings.STORAGE_DIR
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        # Optional in-memory cache for speed
        self._cache: dict[str, DocumentReview] = {}
        self._comparison_cache: dict[str, ComparisonResult] = {}

    def save_session(
        self,
        session_id: str,
        review: DocumentReview,
        raw_file_bytes: bytes,
        filename: str
    ) -> None:
        """Save raw document and structured review in isolated session storage."""
        session_dir = get_session_dir(session_id)

        # 1. Save raw file
        raw_path = session_dir / filename
        with open(raw_path, "wb") as f:
            f.write(raw_file_bytes)

        # 2. Save structured review JSON
        review_path = session_dir / "review.json"
        with open(review_path, "w", encoding="utf-8") as f:
            f.write(review.model_dump_json(indent=2))

        # 3. Cache in-memory
        self._cache[session_id] = review

        log_event("session_saved", session_id=session_id, details={
            "file_size": len(raw_file_bytes),
            "clauses_count": len(review.clauses),
            "flagged_carefully": review.flagged_review_carefully_count,
        })

    def get_session(self, session_id: str) -> DocumentReview:
        """Retrieve the document review for an active session."""
        if session_id in self._cache:
            return self._cache[session_id]

        session_dir = self.storage_dir / session_id
        review_path = session_dir / "review.json"

        if not review_path.exists():
            raise SessionNotFoundError(f"Session {session_id} not found or already deleted.")

        try:
            with open(review_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            review = DocumentReview.model_validate(data)
            self._cache[session_id] = review
            return review
        except Exception as e:
            raise SessionNotFoundError(f"Could not load session data: {e}") from e

    def update_clauses(self, session_id: str, clauses: list[Clause]) -> DocumentReview:
        """Update clauses for a session (e.g. after boundary split/merge or re-evaluation)."""
        review = self.get_session(session_id)
        review.clauses = clauses
        review.total_clauses = len(clauses)

        # Recount flags
        review.flagged_review_carefully_count = sum(1 for c in clauses if c.attention_label.value == "Review carefully")
        review.flagged_worth_checking_count = sum(1 for c in clauses if c.attention_label.value == "Worth checking")
        review.no_issue_count = sum(1 for c in clauses if c.attention_label.value == "No issue detected by these checks")
        review.uncertain_count = sum(1 for c in clauses if c.attention_label.value == "Uncertain / needs manual review")

        # Persist updated review JSON
        session_dir = get_session_dir(session_id)
        review_path = session_dir / "review.json"
        with open(review_path, "w", encoding="utf-8") as f:
            f.write(review.model_dump_json(indent=2))

        self._cache[session_id] = review

        log_event("clauses_updated", session_id=session_id, details={
            "new_clauses_count": len(clauses),
        })
        return review

    def delete_session(self, session_id: str) -> bool:
        """
        Permanently delete the session directory, uploaded files, and cached structures.
        """
        self._cache.pop(session_id, None)

        session_dir = self.storage_dir / session_id
        if session_dir.exists():
            try:
                shutil.rmtree(session_dir)
                log_event("session_deleted", session_id=session_id, details={"status": "purged_from_disk"})
                return True
            except Exception as e:
                log_event("session_delete_failed", session_id=session_id, details={"error": str(e)})
                return False
        return True

    # -----------------------------------------------------------------------
    # Comparison Storage Management
    # -----------------------------------------------------------------------

    def save_comparison(
        self,
        comparison_id: str,
        comparison: ComparisonResult,
        raw_a_bytes: bytes,
        filename_a: str,
        raw_b_bytes: bytes,
        filename_b: str
    ) -> None:
        """Save comparison artifacts and raw contract files in isolated storage."""
        comp_dir = get_session_dir(comparison_id)

        # Save both files
        with open(comp_dir / f"version_a_{filename_a}", "wb") as f:
            f.write(raw_a_bytes)
        with open(comp_dir / f"version_b_{filename_b}", "wb") as f:
            f.write(raw_b_bytes)

        # Save comparison JSON
        comp_json_path = comp_dir / "comparison.json"
        with open(comp_json_path, "w", encoding="utf-8") as f:
            f.write(comparison.model_dump_json(indent=2))

        self._comparison_cache[comparison_id] = comparison

        log_event("comparison_saved", session_id=comparison_id, details={
            "total_alignments": len(comparison.alignments),
            "changed": comparison.summary.changed_count,
            "added": comparison.summary.added_count,
            "removed": comparison.summary.removed_count,
        })

    def get_comparison(self, comparison_id: str) -> ComparisonResult:
        """Retrieve comparison result for an active comparison session."""
        if comparison_id in self._comparison_cache:
            return self._comparison_cache[comparison_id]

        comp_dir = self.storage_dir / comparison_id
        comp_json_path = comp_dir / "comparison.json"

        if not comp_json_path.exists():
            raise SessionNotFoundError(f"Comparison session {comparison_id} not found or already deleted.")

        try:
            with open(comp_json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            comparison = ComparisonResult.model_validate(data)
            self._comparison_cache[comparison_id] = comparison
            return comparison
        except Exception as e:
            raise SessionNotFoundError(f"Could not load comparison data: {e}") from e

    def update_comparison(self, comparison_id: str, comparison: ComparisonResult) -> ComparisonResult:
        """Update and persist an edited comparison result (e.g. after remapping)."""
        comp_dir = get_session_dir(comparison_id)
        comp_json_path = comp_dir / "comparison.json"
        with open(comp_json_path, "w", encoding="utf-8") as f:
            f.write(comparison.model_dump_json(indent=2))

        self._comparison_cache[comparison_id] = comparison
        log_event("comparison_updated", session_id=comparison_id, details={
            "total_alignments": len(comparison.alignments)
        })
        return comparison

    def delete_comparison(self, comparison_id: str) -> bool:
        """Permanently delete comparison session directory and all underlying documents."""
        self._comparison_cache.pop(comparison_id, None)
        comp_dir = self.storage_dir / comparison_id
        if comp_dir.exists():
            try:
                shutil.rmtree(comp_dir)
                log_event("comparison_deleted", session_id=comparison_id, details={"status": "purged_from_disk"})
                return True
            except Exception as e:
                log_event("comparison_delete_failed", session_id=comparison_id, details={"error": str(e)})
                return False
        return True

    def cleanup_expired_sessions(self, ttl_seconds: int | None = None) -> int:
        """Clean up sessions older than TTL."""
        ttl = ttl_seconds or settings.SESSION_TTL_SECONDS
        now = time.time()
        purged_count = 0

        if not self.storage_dir.exists():
            return 0

        for child in self.storage_dir.iterdir():
            if child.is_dir():
                mtime = child.stat().st_mtime
                if now - mtime > ttl:
                    try:
                        shutil.rmtree(child)
                        self._cache.pop(child.name, None)
                        self._comparison_cache.pop(child.name, None)
                        purged_count += 1
                    except Exception:
                        pass

        if purged_count > 0:
            log_event("expired_sessions_cleaned", details={"purged_count": purged_count})
        return purged_count


session_store = SessionStore()
