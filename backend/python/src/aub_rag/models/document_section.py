
from dataclasses import dataclass, field

from src.aub_rag.models.document_zone import DocumentZone
from src.aub_rag.models.section import Section


@dataclass
class DocumentSection:
    """Represents a structurally reconstructed document zone."""

    zone: DocumentZone
    page_numbers: list[int] = field(default_factory=list)
    sections: list[Section] = field(default_factory=list)

    # Source document metadata
    document_id: str | None = None
    file_name: str | None = None
    source_url: str | None = None
    sha256: str | None = None

    @property
    def start_page(self) -> int:
        if not self.page_numbers:
            raise ValueError("Document section contains no pages.")

        return min(self.page_numbers)

    @property
    def end_page(self) -> int:
        if not self.page_numbers:
            raise ValueError("Document section contains no pages.")

        return max(self.page_numbers)

    @property
    def page_count(self) -> int:
        return len(self.page_numbers)
