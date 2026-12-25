
from collections.abc import Mapping, Sequence
from typing import Any

from src.aub_rag.models.section import Section
from src.aub_rag.models.section_type import SectionType

from src.aub_rag.structure.heading_detector import detect_heading
from src.aub_rag.structure.paragraph_builder import build_paragraph



def build_sections(
    pages: Sequence[Mapping[str, Any]],
) -> list[Section]:
    """
    Reconstruct the document's section hierarchy.

    PART headings are root-level sections.
    Level-one numbered sections belong to the current PART,
    when one exists.
    Nested numbered sections use their numbering hierarchy.
    """

    root_sections: list[Section] = []
    section_stack: list[Section] = []

    for page in pages:
        page_number = page.get("page_number")

        if page_number is None:
            raise ValueError(
                "Normalized page is missing 'page_number'."
            )

        for block in page.get("blocks", []):
            heading = detect_heading(block)

            if heading is not None:
                source_block_number = block.get(
                    "source_block_number"
                )

                if source_block_number is None:
                    raise ValueError(
                        f"Heading on page {page_number} is missing "
                        "'source_block_number'."
                    )

                section = Section(
                    section_type=heading.section_type,
                    number=heading.number,
                    title=heading.title,
                    level=heading.level,
                    page_number=page_number,
                    source_block_number=source_block_number,
                )

                # A PART starts a new top-level document part.
                if heading.section_type == SectionType.PART:
                    section_stack.clear()
                    root_sections.append(section)
                    section_stack.append(section)
                    continue

                # Find the numbered parent, if this is a nested heading.
                parent_index = _find_parent_index(
                    heading_number=heading.number,
                    section_stack=section_stack,
                    page_number=page_number,
                )

                if parent_index is not None:
                    parent = section_stack[parent_index]

                    section.parent = parent
                    parent.children.append(section)

                    # Retain ancestors and the parent.
                    section_stack = section_stack[:parent_index + 1]

                elif heading.level == 1:
                    # Find the nearest enclosing PART.
                    part_index = next(
                        (
                            index
                            for index in range(
                                len(section_stack) - 1, -1, -1
                            )
                            if section_stack[index].section_type
                            == SectionType.PART
                        ),
                        None,
                    )

                    if part_index is not None:
                        parent = section_stack[part_index]

                        section.parent = parent
                        parent.children.append(section)

                        # Discard previous numbered sections,
                        # but retain the enclosing PART.
                        section_stack = section_stack[:part_index + 1]

                    else:
                        # No enclosing PART: this is a root section.
                        root_sections.append(section)
                        section_stack.clear()

                else:
                    raise ValueError(
                        f"Cannot find parent for heading "
                        f"'{heading.number}' on page {page_number}. "
                        f"Current hierarchy: "
                        f"{[item.number for item in section_stack]}"
                    )

                section_stack.append(section)
                continue

            # Attach ordinary content to the current section.
            content = build_paragraph(
                block=block,
                page_number=page_number,
            )

            if content is not None and section_stack:
                section_stack[-1].content.append(content)

    return root_sections

def _find_parent_index(
    heading_number: str | None,
    section_stack: list[Section],
    page_number: int,
) -> int | None:
    """
    Find the expected parent in the current section stack.

    For example:
        Heading 2.1.2.2.3
        Expected parent 2.1.2.2

    Returns:
        The index of the parent in the stack, or None
        if no parent exists.

    Does not modify the stack.
    """

    if heading_number is None:
        raise ValueError(
            "A numbered section must have a heading number."
        )

    if "." not in heading_number:
        return None

    expected_parent_number = heading_number.rsplit(".", 1)[0]

    for index in range(len(section_stack) - 1, -1, -1):

        candidate = section_stack[index]

        if candidate.number == expected_parent_number:

            expected_level = heading_number.count(".")

            if candidate.level != expected_level:
                raise ValueError(
                    f"Invalid hierarchy for heading "
                    f"'{heading_number}' on page {page_number}. "
                    f"Expected parent level {expected_level}, "
                    f"but found level {candidate.level}."
                )

            return index

    return None
