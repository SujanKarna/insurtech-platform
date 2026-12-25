
from typing import Any, Mapping

from src.aub_rag.models.content import Content
from src.aub_rag.models.content_type import ContentType


def build_paragraph(
    block: Mapping[str, Any],
    page_number: int,
) -> Content | None:
    """
    Convert a normalized document block into a Content object.

    Preserves the normalized text and its original PDF
    page, block, and line references.
    """

    text = block.get("text", "").strip()

    if not text:
        return None

    source_block_number = block.get("source_block_number")

    if source_block_number is None:
        raise ValueError(
            "Normalized block is missing 'source_block_number'."
        )

    source_line_numbers = [
        line["source_line_number"]
        for line in block.get("lines", [])
        if line.get("source_line_number") is not None
    ]

    return Content(
        content_type=ContentType.PARAGRAPH,
        text=text,
        page_number=page_number,
        block_indices=[source_block_number],
        source_line_numbers=source_line_numbers,
    )
