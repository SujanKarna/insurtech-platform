
import json
from pathlib import Path
from typing import Any

from src.aub_rag.models.raw_document import RawDocument
from src.aub_rag.models.zone import DocumentZoneRange


def _validate_zones(
    page_count: int,
    zones: list[DocumentZoneRange],
) -> dict[int, str]:
    """
    Validate zone ranges and map each page to exactly one zone.
    """

    if not zones:
        raise ValueError("At least one document zone is required.")

    page_zones: dict[int, str] = {}

    for zone_range in zones:

        start_page = zone_range.start_page
        end_page = zone_range.end_page
        zone_name = zone_range.zone.value

        if start_page < 1 or end_page > page_count:
            raise ValueError(
                f"Invalid page range for zone '{zone_name}': "
                f"{start_page}-{end_page}."
            )

        if start_page > end_page:
            raise ValueError(
                f"Invalid page range for zone '{zone_name}'."
            )

        for page_number in range(start_page, end_page + 1):

            if page_number in page_zones:
                raise ValueError(
                    f"Page {page_number} belongs to multiple zones."
                )

            page_zones[page_number] = zone_name

    missing_pages = (
        set(range(1, page_count + 1)) - set(page_zones)
    )

    if missing_pages:
        raise ValueError(
            f"No document zone assigned to pages: "
            f"{sorted(missing_pages)}."
        )

    return page_zones


def _serialize_span(span: Any) -> dict[str, Any]:
    """Serialize a raw text span."""

    return {
        "text": span.text,
        "bbox": [
            span.x0,
            span.y0,
            span.x1,
            span.y1,
        ],
        "font_name": span.font_name,
        "font_size": span.font_size,
        "is_bold": span.is_bold,
        "is_italic": span.is_italic,
    }


def _serialize_line(line: Any) -> dict[str, Any]:
    """Serialize a raw line and its spans."""

    return {
        "line_number": line.line_number,
        "bbox": [
            line.x0,
            line.y0,
            line.x1,
            line.y1,
        ],
        "spans": [
            _serialize_span(span)
            for span in line.spans
        ],
    }


def _serialize_block(block: Any) -> dict[str, Any]:
    """Serialize a raw block and its lines."""

    return {
        "block_number": block.block_number,
        "bbox": [
            block.x0,
            block.y0,
            block.x1,
            block.y1,
        ],
        "lines": [
            _serialize_line(line)
            for line in block.lines
        ],
    }


def _serialize_page(
    page: Any,
    zone: str,
) -> dict[str, Any]:
    """Serialize a raw page and its blocks."""

    return {
        "page_number": page.page_number,
        "width": page.width,
        "height": page.height,
        "zone": zone,
        "blocks": [
            _serialize_block(block)
            for block in page.blocks
        ],
    }


def save_extracted_text(
    document: RawDocument,
    zones: list[DocumentZoneRange],
    output_path: Path,
) -> None:
    """
    Save the complete extracted document structure as JSON.

    Preserves document provenance, zones, pages, blocks,
    lines, spans, formatting and positional information.

    No text normalization or semantic classification is performed.
    """

    if not document.pages:
        raise ValueError(
            "Cannot serialize a document without pages."
        )

    page_count = len(document.pages)

    actual_page_numbers = [
        page.page_number
        for page in document.pages
    ]

    expected_page_numbers = list(
        range(1, page_count + 1)
    )

    if actual_page_numbers != expected_page_numbers:
        raise ValueError(
            "Document pages must be sequential and start at page 1."
        )

    page_zones = _validate_zones(
        page_count=page_count,
        zones=zones,
    )

    provenance = document.provenance

    data = {
        "document_id": "gdv_aub_2020",
        "file_name": provenance.file_name,
        "source_url": provenance.source_url,
        "file_path": str(provenance.file_path),
        "file_size": provenance.file_size,
        "sha256": provenance.sha256,
        "downloaded_at": provenance.downloaded_at.isoformat(),
        "page_count": page_count,

        "zones": [
            {
                "zone": zone.zone.value,
                "start_page": zone.start_page,
                "end_page": zone.end_page,
                "page_count": zone.page_count,
            }
            for zone in zones
        ],

        "pages": [
            _serialize_page(
                page=page,
                zone=page_zones[page.page_number],
            )
            for page in document.pages
        ],
    }

    output_path = Path(output_path)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(
            data,
            file,
            indent=2,
            ensure_ascii=False,
        )
