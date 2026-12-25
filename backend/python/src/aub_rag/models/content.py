
from dataclasses import dataclass, field

from src.aub_rag.models.content_type import ContentType


@dataclass
class Content:
    """Represents a piece of document content belonging to a section."""

    content_type: ContentType
    text: str

    # Original PDF location
    page_number: int | None = None
    block_indices: list[int] = field(default_factory=list)
    source_line_numbers: list[int] = field(default_factory=list)
