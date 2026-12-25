
from dataclasses import dataclass, field

from src.aub_rag.models.section_type import SectionType
from src.aub_rag.models.content import Content


@dataclass
class Section:
    """Represents a structural section of the document."""

    section_type: SectionType
    number: str | None
    title: str
    level: int
    is_repealed: bool = False

    # Original PDF location
    page_number: int | None = None
    source_block_number: int | None = None

    # Hierarchical structure
    children: list["Section"] = field(default_factory=list)
    content: list[Content] = field(default_factory=list)
    parent: "Section | None" = field(default=None, repr=False)
