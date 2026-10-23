class ContractIQError(Exception):
    """Base exception for all application errors."""
    def __init__(self, message: str, user_facing: bool = True):
        super().__init__(message)
        self.message = message
        self.user_facing = user_facing


class FileValidationError(ContractIQError):
    """Raised when an uploaded file fails type, extension, or size validation."""
    pass


class ExtractionError(ContractIQError):
    """Raised when text cannot be extracted from a document (e.g., corrupted or empty)."""
    pass


class SessionNotFoundError(ContractIQError):
    """Raised when a document session ID does not exist or has expired."""
    pass


class ClauseSegmentationError(ContractIQError):
    """Raised when document segmentation encounters an unrecoverable failure."""
    pass
