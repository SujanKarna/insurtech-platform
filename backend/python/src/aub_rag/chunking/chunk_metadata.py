
from dataclasses import dataclass
from typing import Sequence

from src.aub_rag.models.content import Content
from src.aub_rag.models.section import Section
from src.aub_rag.models.section_type import SectionType


@dataclass
class ChunkMetadata:
    """Metadata describing a chunk's structural context and provenance."""

    document_id: str | None
    part_title: str | None
    section_number: str | None
    section_title: str
    section_path: list[str]
    content_types: list[str]
    page_start: int | None
    page_end: int | None


def build_chunk_metadata(
    section: Section,
    contents: Sequence[Content],
    document_id: str | None = None,
) -> ChunkMetadata:
    """
    Build metadata for a chunk from its parent section and content.

    A chunk belongs to one section and retains the source page
    range of the content it contains.
    """

    if not contents:
        raise ValueError(
            "Cannot build chunk metadata without content."
        )

    # Collect section hierarchy.
    hierarchy = []
    current_section: Section | None = section

    while current_section is not None:
        hierarchy.append(current_section)
        current_section = current_section.parent

    hierarchy.reverse()

    # Identify document part.
    part_title = next(
        (
            item.title
            for item in hierarchy
            if item.section_type == SectionType.PART
        ),
        None,
    )

    # Build section path.
    section_path = []

    for item in hierarchy:
        if item.number:
            section_path.append(
                f"{item.number} {item.title}"
            )
        else:
            section_path.append(item.title)

    # Collect unique content types in document order.
    content_types = list(
        dict.fromkeys(
            content.content_type.value
            for content in contents
        )
    )

    # Determine source page range.
    page_numbers = [
        content.page_number
        for content in contents
        if content.page_number is not None
    ]

    page_start = min(page_numbers) if page_numbers else None
    page_end = max(page_numbers) if page_numbers else None

    return ChunkMetadata(
        document_id=document_id,
        part_title=part_title,
        section_number=section.number,
        section_title=section.title,
        section_path=section_path,
        content_types=content_types,
        page_start=page_start,
        page_end=page_end,
    )
