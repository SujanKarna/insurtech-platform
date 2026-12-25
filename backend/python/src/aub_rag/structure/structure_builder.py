
from collections.abc import Mapping
from typing import Any

from src.aub_rag.models.document_section import DocumentSection
from src.aub_rag.models.document_zone import DocumentZone

from src.aub_rag.structure.section_builder import build_sections


def build_document_structure(
    normalized_document: Mapping[str, Any],
) -> DocumentSection:
    """
    Build the structural representation of a normalized document.

    Only pages belonging to the main_content zone are processed.

    Args:
        normalized_document: Loaded normalized JSON document.

    Returns:
        A DocumentSection containing the reconstructed hierarchy.
    """

    pages = normalized_document.get("pages")

    if not isinstance(pages, list) or not pages:
        raise ValueError(
            "Normalized document does not contain a valid pages list."
        )

    # Select only main-content pages.
    main_content_pages = [
        page
        for page in pages
        if page.get("zone") == DocumentZone.MAIN_CONTENT.value
    ]

    if not main_content_pages:
        raise ValueError(
            "No pages belonging to the main_content zone were found."
        )

    # Validate page numbers and ordering.
    page_numbers = []

    for page in main_content_pages:

        page_number = page.get("page_number")

        if not isinstance(page_number, int):
            raise ValueError(
                "A normalized page has a missing or invalid page_number."
            )

        page_numbers.append(page_number)

    if page_numbers != sorted(set(page_numbers)):
        raise ValueError(
            "Main-content pages must have unique, ascending page numbers."
        )

    # Reconstruct the section hierarchy.
    sections = build_sections(main_content_pages)

    if not sections:
        raise ValueError(
            "No document sections could be reconstructed."
        )

    return DocumentSection(
        zone=DocumentZone.MAIN_CONTENT,
        page_numbers=page_numbers,
        sections=sections,
        document_id=normalized_document.get("document_id"),
        file_name=normalized_document.get("file_name"),
        source_url=normalized_document.get("source_url"),
        sha256=normalized_document.get("sha256"),
    )
