
import logging
import re
from typing import Sequence

from src.aub_rag.models.content import Content
from src.aub_rag.models.section import Section
from src.aub_rag.models.chunk import DocumentChunk

from src.aub_rag.chunking.chunk_metadata import (
    build_chunk_metadata,
)


logger = logging.getLogger(__name__)

DEFAULT_MAX_CHUNK_CHARS = 1000


def build_chunks(
    root_sections: Sequence[Section],
    document_id: str | None = None,
    max_chunk_chars: int = DEFAULT_MAX_CHUNK_CHARS,
) -> list[DocumentChunk]:
    """
    Build structure-aware chunks from reconstructed document sections.

    Processing rules:
        1. Collect content from the complete section hierarchy.
        2. Preserve original document order using page and block numbers.
        3. Group consecutive content belonging to the same section.
        4. Start a new chunk when the target character limit is reached.
        5. Never combine content from different sections.
        6. Preserve oversized individual content objects intact.

    Args:
        root_sections: Top-level sections of the reconstructed document.
        document_id: Identifier of the source document.
        max_chunk_chars: Target maximum number of characters per chunk.

    Returns:
        A list of DocumentChunk objects.
    """

    if max_chunk_chars <= 0:
        raise ValueError(
            "max_chunk_chars must be greater than zero."
        )

    # 1. Collect content together with its owning section.
    entries = _collect_content_entries(root_sections)

    # 2. Restore original document order.
    entries.sort(key=_document_order_key)

    chunks: list[DocumentChunk] = []

    current_section: Section | None = None
    current_contents: list[Content] = []
    current_length = 0

    # 3. Group consecutive content into chunks.
    for section, content in entries:

        text = content.text.strip()

        if not text:
            continue

        # Do not combine content from different sections.
        if current_section is not None and section is not current_section:

            if current_contents:
                chunks.append(
                    _create_chunk(
                        section=current_section,
                        contents=current_contents,
                        document_id=document_id,
                        chunk_index=len(chunks),
                    )
                )

            current_contents = []
            current_length = 0

        current_section = section

        # Account for the separator between content objects.
        separator_length = 2 if current_contents else 0
        proposed_length = current_length + separator_length + len(text)

        # Start a new chunk if adding this content exceeds the target.
        if current_contents and proposed_length > max_chunk_chars:

            chunks.append(
                _create_chunk(
                    section=current_section,
                    contents=current_contents,
                    document_id=document_id,
                    chunk_index=len(chunks),
                )
            )

            current_contents = []
            current_length = 0

        # Keep an individual content object intact, even if oversized.
        if len(text) > max_chunk_chars:
            logger.warning(
                "Content exceeds the chunk target (%s > %s characters). "
                "Keeping it intact. Page: %s, blocks: %s",
                len(text),
                max_chunk_chars,
                content.page_number,
                content.block_indices,
            )

        current_contents.append(content)

        current_length += (
            len(text) + (2 if len(current_contents) > 1 else 0)
        )

    # 4. Add the final chunk.
    if current_section is not None and current_contents:
        chunks.append(
            _create_chunk(
                section=current_section,
                contents=current_contents,
                document_id=document_id,
                chunk_index=len(chunks),
            )
        )

    logger.info(
        "Created %s chunks from %s content objects.",
        len(chunks),
        len(entries),
    )

    return chunks


def _collect_content_entries(
    root_sections: Sequence[Section],
) -> list[tuple[Section, Content]]:
    """
    Collect content from every section while preserving ownership.

    Each content object remains associated with the section
    to which it was originally attached.
    """

    entries: list[tuple[Section, Content]] = []

    def visit(section: Section) -> None:

        for content in section.content:
            entries.append((section, content))

        for child in section.children:
            visit(child)

    for section in root_sections:
        visit(section)

    return entries


def _document_order_key(
    entry: tuple[Section, Content],
) -> tuple[int, int]:
    """Return a sorting key based on original PDF location."""

    _, content = entry

    page_number = (
        content.page_number
        if content.page_number is not None
        else float("inf")
    )

    block_number = (
        min(content.block_indices)
        if content.block_indices
        else float("inf")
    )

    return page_number, block_number


def _create_chunk(
    section: Section,
    contents: list[Content],
    document_id: str | None,
    chunk_index: int,
) -> DocumentChunk:
    """Create a DocumentChunk with its text and metadata."""

    metadata = build_chunk_metadata(
        section=section,
        contents=contents,
        document_id=document_id,
    )

    text = "\n\n".join(
        content.text.strip()
        for content in contents
        if content.text.strip()
    )

    document_prefix = _create_document_prefix(document_id)

    chunk_id = f"{document_prefix}_{chunk_index:04d}"

    return DocumentChunk(
        chunk_id=chunk_id,
        chunk_index=chunk_index,
        text=text,
        document_id=metadata.document_id,
        part_title=metadata.part_title,
        section_number=metadata.section_number,
        section_title=metadata.section_title,
        section_path=metadata.section_path,
        content_types=metadata.content_types,
        page_start=metadata.page_start,
        page_end=metadata.page_end,
    )


def _create_document_prefix(
    document_id: str | None,
) -> str:
    """Create a safe identifier prefix for chunk IDs."""

    if not document_id:
        return "document"

    prefix = re.sub(
        r"[^a-zA-Z0-9_-]+",
        "_",
        document_id.strip(),
    ).strip("_")

    return prefix or "document"
