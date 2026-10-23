from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class PageSpan:
    page_number: int  # 1-indexed
    text: str
    char_start: int
    char_end: int


@dataclass
class ExtractedDocument:
    raw_text: str
    file_type: str
    page_count: int
    pages: list[PageSpan] = field(default_factory=list)


class DocumentParser(ABC):
    """Abstract base class for document text extractors."""

    @abstractmethod
    def parse(self, file_path: Path) -> ExtractedDocument:
        """Parse the given file and return structured document text."""
        pass
