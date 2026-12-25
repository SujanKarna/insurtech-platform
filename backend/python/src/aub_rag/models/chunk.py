
from dataclasses import dataclass, field


@dataclass
class DocumentChunk:
    """
    A structure-aware chunk ready for embedding.

    Stores the text to be embedded together with structural
    metadata and source page references.
    """

    # Chunk identity
    chunk_id: str
    chunk_index: int

    # Embedding content
    text: str

    # Document information
    document_id: str | None = None

    # Structural context
    part_title: str | None = None

    section_number: str | None = None
    section_title: str | None = None

    section_path: list[str] = field(
        default_factory=list
    )

    # Content classification
    content_types: list[str] = field(
        default_factory=list
    )

    # Source location
    page_start: int | None = None
    page_end: int | None = None
