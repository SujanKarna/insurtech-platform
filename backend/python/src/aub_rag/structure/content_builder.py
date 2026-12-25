
from typing import Any, Mapping

from src.aub_rag.models.content import Content
from src.aub_rag.models.content_type import ContentType
from src.aub_rag.structure.content_classifier import classify_content


def build_content(
    block: Mapping[str, Any],
    page_number: int,
) -> Content | None:
    """
    Convert a normalized document block into a Content object.

    Responsibilities:
        1. Validate and retrieve normalized block text.
        2. Classify the content.
        3. Preserve original PDF page, block, and line references.
        4. Create a Content object.

    The original normalized text is preserved.

    Note:
        A block classified as LIST remains one LIST content object.
        Individual LIST_ITEM objects can be extracted in a later stage.
    """

    text = block.get("text", "").strip()

    if not text:
        return None

    source_block_number = block.get("source_block_number")

    if source_block_number is None:
        raise ValueError(
            "Normalized block is missing 'source_block_number'."
        )

    # Classify the normalized block.
    content_type = classify_content(block)

    # Preserve the original PDF line references.
    source_line_numbers = [
        line["source_line_number"]
        for line in block.get("lines", [])
        if line.get("source_line_number") is not None
    ]

    return Content(
        content_type=content_type,
        text=text,
        page_number=page_number,
        block_indices=[source_block_number],
        source_line_numbers=source_line_numbers,
    )
