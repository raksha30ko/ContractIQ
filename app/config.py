import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings configured via environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "ContractIQ"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = "development"
    DEBUG: bool = False

    HOST: str = "127.0.0.1"
    PORT: int = 8000

    # Privacy & Storage constraints
    BASE_DIR: Path = Path(__file__).resolve().parent.parent
    STORAGE_DIR: Path = BASE_DIR / "temp_storage"
    UPLOAD_MAX_SIZE_BYTES: int = 10 * 1024 * 1024  # 10 MB limit
    ALLOWED_EXTENSIONS: set[str] = {"pdf", "docx", "txt"}
    SESSION_TTL_SECONDS: int = 3600  # 1 hour retention by default

    # Educational scope & jurisdiction baseline
    SUPPORTED_DOMAIN: str = "Consumer Residential Lease Agreement"
    SUPPORTED_JURISDICTION: str = "US-GENERAL"
    DISCLAIMER_TEXT: str = (
        "Educational Document-Analysis Tool Notice: ContractIQ is an automated reading aid for informational "
        "and educational purposes only. It is NOT legal advice, NOT an attorney, and does NOT determine legal validity, "
        "enforceability, or overall contractual safety. Consult a licensed attorney in your jurisdiction for legal advice."
    )


settings = Settings()
