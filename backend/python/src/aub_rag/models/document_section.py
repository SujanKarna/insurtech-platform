from dataclasses import dataclass, field

from src.aub_rag.models.document_zone import DocumentZone
from src.aub_rag.models.raw_page import RawPage
from src.aub_rag.models.section import Section


@dataclass
class DocumentSection:

    zone: DocumentZone

    pages: list[RawPage] = field(
        default_factory=list
    )

    sections: list[Section] = field(
        default_factory=list
    )

    @property
    def start_page(self) -> int:
        return self.pages[0].page_number

    @property
    def end_page(self) -> int:
        return self.pages[-1].page_number

    @property
    def page_count(self) -> int:
        return len(self.pages)