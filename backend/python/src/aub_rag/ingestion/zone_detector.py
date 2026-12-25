
import re

from src.aub_rag.models.document_zone import DocumentZone
from src.aub_rag.models.raw_document import RawDocument
from src.aub_rag.models.raw_page import RawPage
from src.aub_rag.models.zone import DocumentZoneRange


def detect_zones(
    document: RawDocument,
) -> list[DocumentZoneRange]:
    """
    Detect the high-level zones of the GDV AUB 2020 document.

    Expected structure:

        INTRO
        TOC
        MAIN_CONTENT

    Returns:
        A list of non-overlapping document zone ranges.
    """

    if not document.pages:
        raise ValueError("Cannot detect zones in an empty document.")

    # Validate sequential page numbering.
    page_numbers = [
        page.page_number
        for page in document.pages
    ]

    expected_page_numbers = list(
        range(1, len(document.pages) + 1)
    )

    if page_numbers != expected_page_numbers:
        raise ValueError(
            "Document pages must be sequential and start at page 1."
        )

    toc_page = find_toc_page(document)

    if toc_page is None:
        raise ValueError(
            "Could not identify the table of contents."
        )

    main_content_page = find_main_content_start(
        document,
        start_page=toc_page + 1,
    )

    if main_content_page is None:
        raise ValueError(
            "Could not identify the beginning of the main content."
        )

    if main_content_page <= toc_page:
        raise ValueError(
            "Main content must start after the table of contents."
        )

    zones: list[DocumentZoneRange] = []

    # INTRO
    if toc_page > 1:
        zones.append(
            DocumentZoneRange(
                zone=DocumentZone.INTRO,
                start_page=1,
                end_page=toc_page - 1,
            )
        )

    # TABLE OF CONTENTS
    zones.append(
        DocumentZoneRange(
            zone=DocumentZone.TOC,
            start_page=toc_page,
            end_page=main_content_page - 1,
        )
    )

    # MAIN CONTENT
    zones.append(
        DocumentZoneRange(
            zone=DocumentZone.MAIN_CONTENT,
            start_page=main_content_page,
            end_page=document.pages[-1].page_number,
        )
    )

    return zones


# =======================================================
# TABLE OF CONTENTS
# =======================================================

def find_toc_page(
    document: RawDocument,
) -> int | None:

    for page in document.pages:
        for block in page.blocks:

            text = get_block_text(block)
            normalized = normalize_whitespace_for_matching(text)

            if "inhaltsverzeichnis" in normalized.lower():
                return page.page_number

    return None


# =======================================================
# MAIN CONTENT
# =======================================================

def find_main_content_start(
    document: RawDocument,
    start_page: int,
) -> int | None:
    """
    Find the first page of the actual AUB content.

    The first real content page should contain:

        1 Was ist versichert?
        1.1 Grundsatz

    followed by explanatory text.
    """

    for page in document.pages:

        if page.page_number < start_page:
            continue

        if is_main_content_page(page):
            return page.page_number

    return None


def is_main_content_page(
    page: RawPage,
) -> bool:
    """
    Determine whether a page contains the beginning
    of the main insurance conditions.
    """

    block_texts = [
        normalize_whitespace_for_matching(
            get_block_text(block)
        )
        for block in page.blocks
    ]

    block_texts = [
        text
        for text in block_texts
        if text
    ]

    if not block_texts:
        return False

    has_first_section = any(
        matches_first_section(text)
        for text in block_texts
    )

    if not has_first_section:
        return False

    has_first_subsection = any(
        matches_first_subsection(text)
        for text in block_texts
    )

    if not has_first_subsection:
        return False

    return has_body_text_after_heading(block_texts)


def matches_first_section(
    text: str,
) -> bool:
    """Match the first AUB section heading."""

    pattern = r"^1\s+was\s+ist\s+versichert\s*\??$"

    return bool(
        re.fullmatch(
            pattern,
            text,
            re.IGNORECASE,
        )
    )


def matches_first_subsection(
    text: str,
) -> bool:
    """Match the first AUB subsection heading."""

    pattern = r"^1\.1\s+grundsatz$"

    return bool(
        re.fullmatch(
            pattern,
            text,
            re.IGNORECASE,
        )
    )


def has_body_text_after_heading(
    block_texts: list[str],
) -> bool:
    """
    Check whether explanatory text follows the 1.1 heading.
    """

    for index, text in enumerate(block_texts):

        if not matches_first_subsection(text):
            continue

        for following_text in block_texts[index + 1:]:

            if not following_text:
                continue

            if is_structural_heading(following_text):
                continue

            if len(following_text) >= 40:
                return True

    return False


# ======================================================
# TEXT HELPERS
# ======================================================

def get_block_text(block) -> str:
    """Combine the text spans of a block in reading order."""

    return "".join(
        span.text
        for line in block.lines
        for span in line.spans
        if span.text
    )


def normalize_whitespace_for_matching(
    text: str,
) -> str:
    """
    Normalize whitespace for structural matching only.

    This does not modify the original document text.
    """

    return " ".join(text.split()).strip()


def is_structural_heading(
    text: str,
) -> bool:
    """
    Identify numbered structural headings.

    Examples:
        1 Was ist versichert?
        1.1 Grundsatz
        1.4.3 Unfälle unter Wasser
    """

    return bool(
        re.match(
            r"^\d+(?:\.\d+)*\s+",
            text,
        )
    )
