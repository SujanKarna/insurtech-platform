
import re
from dataclasses import dataclass
from typing import Any, Mapping

from src.aub_rag.models.section_type import SectionType


NUMBERED_HEADING_PATTERN = re.compile(
    r"^\s*"
    r"(?P<number>\d+(?:\.\d+)*)"
    r"\.?"
    r"\s+"
    r"(?P<title>[A-Za-zÄÖÜäöüß].*?)"
    r"\s*$"
)

PART_HEADINGS = {
    "der versicherungsumfang",
    "der leistungsfall",
    "die vertragsdauer",
    "der versicherungsbeitrag",
    "weitere bestimmungen",
}

# Text patterns that indicate notes or footnotes rather than headings.
NON_HEADING_PREFIXES = (
    "hinweis:",
)


@dataclass
class DetectedHeading:
    """Represents a heading detected in a normalized text block."""

    number: str | None
    title: str
    level: int
    section_type: SectionType
    is_repealed: bool = False


def detect_heading(
    block: Mapping[str, Any],
) -> DetectedHeading | None:
    """
    Detect a structural heading in a normalized document block.

    Detection uses:
    - normalized block text;
    - bold formatting;
    - numbered heading patterns;
    - known unnumbered part headings.

    Footnotes and explanatory notes are excluded.
    """

    text = block.get("text", "").strip()

    if not text:
        return None

    # Structural headings in this document use bold formatting.
    if not _is_bold_block(block):
        return None

    normalized_text = _normalize_heading_text(text)

    # Detect known unnumbered document parts.
    if normalized_text in PART_HEADINGS:
        return DetectedHeading(
            number=None,
            title=text,
            level=0,
            section_type=SectionType.PART,
        )

    match = NUMBERED_HEADING_PATTERN.match(text)

    if not match:
        return None

    number = match.group("number")
    title = match.group("title").strip()

    if not title:
        return None

    normalized_title = title.casefold()

    # Reject footnotes and explanatory notes.
    if normalized_title.startswith(NON_HEADING_PREFIXES):
        return None

    level = number.count(".") + 1
    is_repealed = normalized_title == "gestrichen"

    return DetectedHeading(
        number=number,
        title=title,
        level=level,
        section_type=_get_section_type(level),
        is_repealed=is_repealed,
    )

def _is_bold_block(block: Mapping[str, Any]) -> bool:
    """
    Return True when all meaningful text spans are bold.

    A numbered legal provision may have a bold number
    followed by regular body text. Such a block is not
    considered a structural heading.
    """

    spans = [
        span
        for line in block.get("lines", [])
        for span in line.get("spans", [])
        if span.get("text", "").strip()
    ]

    if not spans:
        return False

    return all(
        span.get("is_bold", False)
        for span in spans
    )

def _normalize_heading_text(text: str) -> str:
    return " ".join(text.casefold().split())


def _get_section_type(level: int) -> SectionType:
    if level == 1:
        return SectionType.SECTION

    if level >= 2:
        return SectionType.SUBSECTION

    return SectionType.UNKNOWN
