from dataclasses import dataclass, field

from src.aub_rag.models.provenance import DocumentProvenance
from src.aub_rag.models.raw_page import RawPage


@dataclass
class RawDocument:
    """
    Represents the raw extracted representation of a PDF document.
    """

    provenance: DocumentProvenance

    pages: list[RawPage] = field(
        default_factory=list
    )