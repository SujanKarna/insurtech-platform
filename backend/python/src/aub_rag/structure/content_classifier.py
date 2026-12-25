
from typing import Any, Mapping

from src.aub_rag.models.content_type import ContentType


# --------------------------------------------------
# 1. Classification markers
# --------------------------------------------------

BULLET_MARKERS = {
    "•",
    "●",
    "▪",
    "◦",
    "‣",
    "⁃",
}

EXAMPLE_PREFIXES = (
    "beispiel:",
    "beispiele:",
)

NOTE_PREFIXES = (
    "hinweis:",
)


# --------------------------------------------------
# 2. Main classification
# --------------------------------------------------

def classify_content(
    block: Mapping[str, Any],
) -> ContentType:
    """
    Classify a normalized document block.

    Classification priority:
        1. Example
        2. Note
        3. Table
        4. List
        5. Paragraph

    Uses text, span formatting, and positional metadata.
    Does not modify the source block.
    """

    text = block.get("text", "").strip()

    if not text:
        return ContentType.UNKNOWN

    normalized_text = text.casefold()

    # Examples
    if normalized_text.startswith(EXAMPLE_PREFIXES):
        return ContentType.EXAMPLE

    # Notes
    if normalized_text.startswith(NOTE_PREFIXES):
        return ContentType.NOTE

    # Tables: detect repeated horizontal column positions.
    if _has_multiple_columns(block):
        return ContentType.TABLE

    # Lists: inspect individual spans and line text.
    if _contains_bullet(block):
        return ContentType.LIST

    return ContentType.PARAGRAPH


# --------------------------------------------------
# 3. Bullet detection
# --------------------------------------------------

def _contains_bullet(
    block: Mapping[str, Any],
) -> bool:
    """Detect bullet markers in normalized spans or lines."""

    for line in block.get("lines", []):

        # Inspect individual spans.
        for span in line.get("spans", []):

            span_text = span.get("text", "").strip()

            if span_text in BULLET_MARKERS:
                return True

        # Fallback: inspect line text.
        line_text = line.get("text", "").lstrip()

        if any(
            line_text.startswith(marker)
            for marker in BULLET_MARKERS
        ):
            return True

    return False


# --------------------------------------------------
# 4. Table detection
# --------------------------------------------------

def _has_multiple_columns(
    block: Mapping[str, Any],
    tolerance: float = 15.0,
    minimum_column_gap: float = 40.0,
) -> bool:
    """
    Detect repeated horizontal span positions.

    Multiple recurring x-coordinates suggest that
    the block contains separate table columns.

    This is a heuristic, not a complete table detector.
    """

    x_positions = []

    for line in block.get("lines", []):

        for span in line.get("spans", []):

            span_text = span.get("text", "").strip()

            if not span_text:
                continue

            bbox = span.get("bbox")

            if not bbox or len(bbox) < 4:
                continue

            x_positions.append(float(bbox[0]))

    if len(x_positions) < 4:
        return False

    # Group nearby x-coordinates into columns.
    x_positions.sort()

    columns: list[list[float]] = []

    for x_position in x_positions:

        if (
            not columns
            or x_position - columns[-1][-1] > tolerance
        ):
            columns.append([x_position])
        else:
            columns[-1].append(x_position)

    # Keep only recurring column positions.
    recurring_columns = [
        column
        for column in columns
        if len(column) >= 2
    ]

    if len(recurring_columns) < 2:
        return False

    # Confirm that columns are sufficiently separated.
    column_centers = [
        sum(column) / len(column)
        for column in recurring_columns
    ]

    return any(
        abs(right - left) >= minimum_column_gap
        for index, left in enumerate(column_centers)
        for right in column_centers[index + 1:]
    )
