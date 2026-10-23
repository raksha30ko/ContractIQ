from pathlib import Path
from app.config import settings
from app.core.exceptions import FileValidationError


# Magic byte signatures
MAGIC_BYTES = {
    "pdf": b"%PDF-",
    "docx": b"PK\x03\x04",  # Standard ZIP archive signature used by docx
}


def validate_file_upload(file_path: Path, filename: str) -> str:
    """
    Validate that an uploaded file is within allowable size, has an allowed extension,
    and has matching magic bytes where applicable. Returns the normalized extension (e.g., 'pdf').
    """
    if not file_path.exists():
        raise FileValidationError("Uploaded file does not exist on disk.")

    file_size = file_path.stat().st_size
    if file_size == 0:
        raise FileValidationError("Uploaded file is completely empty.")

    if file_size > settings.UPLOAD_MAX_SIZE_BYTES:
        max_mb = settings.UPLOAD_MAX_SIZE_BYTES // (1024 * 1024)
        raise FileValidationError(f"File size exceeds the maximum limit of {max_mb} MB.")

    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in settings.ALLOWED_EXTENSIONS:
        allowed_str = ", ".join(f".{e}" for e in sorted(settings.ALLOWED_EXTENSIONS))
        raise FileValidationError(f"Unsupported file format '.{ext}'. Supported formats are: {allowed_str}.")

    # Magic byte verification
    if ext in MAGIC_BYTES:
        expected_sig = MAGIC_BYTES[ext]
        with open(file_path, "rb") as f:
            header = f.read(len(expected_sig))
            if header != expected_sig:
                raise FileValidationError(
                    f"File extension '.{ext}' does not match the actual file format signature."
                )

    return ext
