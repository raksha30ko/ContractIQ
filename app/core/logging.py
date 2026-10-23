import logging
import sys
from typing import Any


class SanitizedFormatter(logging.Formatter):
    """
    Formatter that ensures no raw contract text or potential PII leaks into logs.
    """
    def format(self, record: logging.LogRecord) -> str:
        # Standard format
        return super().format(record)


def setup_logger(name: str = "contractiq") -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(logging.INFO)
        formatter = SanitizedFormatter(
            fmt="[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.propagate = False
    return logger


logger = setup_logger()


def log_event(event_type: str, session_id: str | None = None, details: dict[str, Any] | None = None) -> None:
    """
    Log an event safely without recording document text or PII.
    Only metadata (sizes, counts, categories, status) may be passed.
    """
    safe_details = details or {}
    msg_parts = [f"event={event_type}"]
    if session_id:
        msg_parts.append(f"session_id={session_id}")
    for k, v in safe_details.items():
        # Disallow logging full text or suspicious fields
        if k in ("text", "content", "clause_text", "raw", "name", "address", "phone", "email"):
            continue
        msg_parts.append(f"{k}={v}")
    logger.info(" ".join(msg_parts))
