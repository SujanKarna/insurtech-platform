
import json
import re
import unicodedata

from pathlib import Path
from typing import Any


# ==================================================
# 1. Document-specific configuration
# ==================================================

TARGET_ZONE = "main_content"

# The running header appears near the top of each page.
HEADER_MAX_VERTICAL_RATIO = 0.10

# Exact running header used in GDV AUB 2020.
HEADER_TEXT = "Allgemeine Unfallversicherungsbedingungen AUB 2020"


# ==================================================
# 2. Basic text normalization
# ==================================================

def normalize_text(text: str) -> str:
    """Normalize whitespace and common PDF extraction characters."""

    if not text:
        return ""

    text = unicodedata.normalize("NFC", text)

    # Replace non-breaking spaces.
    text = text.replace("\u00a0", " ")

    # Remove soft hyphens.
    text = text.replace("\u00ad", "")

    # Normalize bullet characters.
    text = text.replace("\uf0b7", "•")
    text = text.replace("\u2022", "•")
    text = text.replace("\u25aa", "•")
    text = text.replace("\u25cf", "•")

    # Normalize whitespace.
    text = re.sub(r"[\t\r\f\v]+", " ", text)
    text = re.sub(r" {2,}", " ", text)

    return text.strip()


# ==================================================
# 3. Handle letter-spaced headings
# ==================================================

def normalize_spaced_heading(
    text: str,
    spans: list[dict[str, Any]],
) -> str:
    """
    Repair letter-spaced headings found in GDV AUB 2020.

    Example:
        D e r V e r s i c h e r u n g s u m f a n g

    Result:
        Der Versicherungsumfang

    Only applies to bold text that looks like a
    letter-spaced heading.
    """

    is_bold = any(
        span.get("is_bold", False)
        for span in spans
    )

    if not is_bold:
        return text

    # Require at least six single-letter groups.
    if not re.fullmatch(
        r"(?:[A-Za-zÄÖÜäöüß]\s+){5,}[A-Za-zÄÖÜäöüß]",
        text,
    ):
        return text

    # Remove spaces between individual letters.
    compact = re.sub(r"\s+", "", text)

    # Restore word boundaries before internal uppercase letters.
    compact = re.sub(
        r"(?<=[a-zäöüß])(?=[A-ZÄÖÜ])",
        " ",
        compact,
    )

    return compact.strip()


# ==================================================
# 4. Extract normalized line text
# ==================================================

def normalize_line(
    line: dict[str, Any],
) -> dict[str, Any]:
    """
    Convert serialized spans into a normalized line.

    Original font and position metadata are retained.
    """

    original_spans = line.get("spans", [])

    normalized_spans = []

    for span in original_spans:

        span_text = normalize_text(
            span.get("text", "")
        )

        normalized_spans.append({
            **span,
            "text": span_text,
        })

    # Reconstruct the line without inserting spaces
    # between spans: PDF spans may belong to one word.
    text = "".join(
        span["text"]
        for span in normalized_spans
    )

    text = normalize_text(text)

    # Repair the specially spaced section heading.
    text = normalize_spaced_heading(
        text,
        normalized_spans,
    )

    return {
        "source_line_number": line["line_number"],
        "text": text,
        "bbox": line.get("bbox"),
        "spans": normalized_spans,
        "source_line_numbers": [
            line["line_number"]
        ],
    }


# ==================================================
# 5. Identify the running page header
# ==================================================

def is_running_header(
    block: dict[str, Any],
    page_height: float,
) -> bool:
    """
    Identify the repeated GDV AUB 2020 page header.

    Example:
        Allgemeine Unfallversicherungsbedingungen AUB 2020
        5

    The page number changes on subsequent pages.
    """

    bbox = block.get("bbox")

    if not bbox or page_height <= 0:
        return False

    vertical_position = bbox[1] / page_height

    if vertical_position > HEADER_MAX_VERTICAL_RATIO:
        return False

    # Combine text from all lines in the block.
    block_text = " ".join(
        "".join(
            span.get("text", "")
            for span in line.get("spans", [])
        )
        for line in block.get("lines", [])
    )

    block_text = normalize_text(block_text)

    # Remove only the optional trailing page number
    # when matching the known running header.
    pattern = re.escape(HEADER_TEXT) + r"(?:\s+\d{1,2})?"

    return bool(
        re.fullmatch(pattern, block_text)
    )


# ==================================================
# 6. Remove exact duplicate extraction lines
# ==================================================

def same_position(
    bbox_a: list[float] | None,
    bbox_b: list[float] | None,
    tolerance: float = 1.5,
) -> bool:
    """Check whether two lines occupy almost the same position."""

    if not bbox_a or not bbox_b:
        return False

    if len(bbox_a) != 4 or len(bbox_b) != 4:
        return False

    return all(
        abs(a - b) <= tolerance
        for a, b in zip(bbox_a, bbox_b)
    )


def remove_exact_duplicate_lines(
    lines: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], int]:
    """
    Remove lines only when both their text and position match.

    Repeated wording at different positions is preserved.
    """

    retained = []
    removed_count = 0

    for line in lines:

        duplicate = any(
            existing["text"] == line["text"]
            and same_position(
                existing["bbox"],
                line["bbox"],
            )
            for existing in retained
        )

        if duplicate:
            removed_count += 1
        else:
            retained.append(line)

    return retained, removed_count


# ==================================================
# 7. Repair words split across PDF lines
# ==================================================

def dehyphenate_lines(
    lines: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Join words split at PDF line endings.

    Examples:
        Kraftanstren- + gung -> Kraftanstrengung
        norma- + len -> normalen

    This is restricted to lines within the same PDF block.
    """

    if not lines:
        return []

    result = []

    for line in lines:

        current_text = line["text"]

        if result:

            previous_text = result[-1]["text"]

            if (
                previous_text.endswith("-")
                and current_text
                and current_text[0].islower()
            ):

                result[-1]["text"] = (
                    previous_text[:-1] + current_text
                )

                result[-1]["source_line_numbers"].extend(
                    line["source_line_numbers"]
                )

                continue

        result.append(line.copy())

    return result


# ==================================================
# 8. Normalize blocks
# ==================================================

def normalize_block(
    block: dict[str, Any],
) -> tuple[dict[str, Any] | None, int]:
    """Normalize lines and reconstruct one PDF block."""

    normalized_lines = []

    for line in block.get("lines", []):

        normalized_line = normalize_line(line)

        if normalized_line["text"]:
            normalized_lines.append(normalized_line)

    normalized_lines, duplicate_count = (
        remove_exact_duplicate_lines(normalized_lines)
    )

    normalized_lines = dehyphenate_lines(
        normalized_lines
    )

    if not normalized_lines:
        return None, duplicate_count

    block_text = " ".join(
        line["text"]
        for line in normalized_lines
    ).strip()

    if not block_text:
        return None, duplicate_count

    return {
        "source_block_number": block["block_number"],
        "bbox": block.get("bbox"),
        "text": block_text,
        "lines": normalized_lines,
    }, duplicate_count


# ==================================================
# 9. Normalize pages
# ==================================================

def normalize_page(
    page: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, int]]:
    """Normalize all blocks belonging to one page."""

    normalized_blocks = []

    statistics = {
        "headers_removed": 0,
        "duplicate_lines_removed": 0,
    }

    for block in page.get("blocks", []):

        # Remove the known running header before
        # processing its individual lines.
        if is_running_header(block, page["height"]):
            statistics["headers_removed"] += 1
            continue

        normalized_block, duplicate_count = (
            normalize_block(block)
        )

        statistics["duplicate_lines_removed"] += (
            duplicate_count
        )

        if normalized_block:
            normalized_blocks.append(normalized_block)

    normalized_page = {
        "page_number": page["page_number"],
        "width": page["width"],
        "height": page["height"],
        "zone": page["zone"],
        "blocks": normalized_blocks,
    }

    return normalized_page, statistics


# ==================================================
# 10. Main normalization function
# ==================================================

def normalize_extracted_document(
    input_path: Path,
    output_path: Path,
) -> dict[str, Any]:
    """
    Normalize the main-content zone of GDV AUB 2020.

    Reads the raw serialized extraction and writes
    a normalized document while retaining provenance.
    """

    input_path = Path(input_path)
    output_path = Path(output_path)

    if not input_path.is_file():
        raise FileNotFoundError(
            f"Extracted document not found: {input_path}"
        )

    with input_path.open("r", encoding="utf-8") as file:
        document = json.load(file)

    pages = document.get("pages")

    if not isinstance(pages, list):
        raise ValueError(
            "Extracted document does not contain a valid pages list."
        )

    main_pages = [
        page
        for page in pages
        if page.get("zone") == TARGET_ZONE
    ]

    if not main_pages:
        raise ValueError(
            f"No pages found in zone '{TARGET_ZONE}'."
        )

    normalized_pages = []

    total_headers_removed = 0
    total_duplicates_removed = 0

    for page in main_pages:

        normalized_page, statistics = normalize_page(page)

        normalized_pages.append(normalized_page)

        total_headers_removed += (
            statistics["headers_removed"]
        )

        total_duplicates_removed += (
            statistics["duplicate_lines_removed"]
        )

    normalized_document = {
        "document_id": document.get("document_id"),
        "file_name": document.get("file_name"),
        "source_url": document.get("source_url"),
        "sha256": document.get("sha256"),
        "page_count": len(normalized_pages),
        "source_page_count": document.get("page_count"),
        "processed_zone": TARGET_ZONE,
        "normalization": {
            "method": "gdv_aub_2020_structure_aware",
            "running_headers_removed": total_headers_removed,
            "duplicate_lines_removed": total_duplicates_removed,
        },
        "pages": normalized_pages,
    }

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(
            normalized_document,
            file,
            indent=2,
            ensure_ascii=False,
        )

    return normalized_document
