import os
import re
import uuid
from pathlib import Path
from app.config import settings
from app.core.exceptions import FileValidationError


def generate_session_id() -> str:
    """Generate a cryptographically secure random session ID."""
    return str(uuid.uuid4())


def sanitize_filename(filename: str) -> str:
    """
    Sanitize an uploaded filename to prevent directory traversal or malicious characters.
    """
    clean_name = os.path.basename(filename)
    clean_name = re.sub(r"[^\w\.-]", "_", clean_name)
    if not clean_name:
        clean_name = f"document_{uuid.uuid4().hex[:8]}.txt"
    return clean_name


def get_session_dir(session_id: str) -> Path:
    """
    Get and ensure existence of an isolated session storage directory.
    Validates that the session_id is a valid UUID to prevent path traversal.
    """
    try:
        uuid.UUID(session_id)
    except ValueError as exc:
        raise FileValidationError("Invalid session identifier.") from exc

    session_path = settings.STORAGE_DIR / session_id
    session_path.mkdir(parents=True, exist_ok=True)
    return session_path
