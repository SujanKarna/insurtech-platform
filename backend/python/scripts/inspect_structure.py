
import json

from config.paths import get_artifact_path

from src.aub_rag.models.section import Section
from src.aub_rag.structure.section_builder import build_sections
from src.aub_rag.structure.heading_detector import detect_heading


# =========================================================
# 1. LOAD NORMALIZED DOCUMENT
# =========================================================

def load_normalized_document() -> dict:
    """Load the normalized GDV AUB document."""

    normalized_path = get_artifact_path(
        "gdv_aub",
        "normalized_text",
    )

    with normalized_path.open("r", encoding="utf-8") as file:
        return json.load(file)


# =========================================================
# 2. PRINT SECTION TREE
# =========================================================

def print_section_tree(
    sections: list[Section],
    indent: int = 0,
) -> None:
    """Print the reconstructed section hierarchy."""

    for section in sections:

        prefix = "    " * indent

        number = (
            f"{section.number} "
            if section.number
            else ""
        )

        print(
            f"{prefix}{number}{section.title} "
            f"[level={section.level}]"
        )

        print(
            f"{prefix}    "
            f"Page: {section.page_number} | "
            f"Block: {section.source_block_number} | "
            f"Content blocks: {len(section.content)}"
        )

        if section.children:
            print_section_tree(
                section.children,
                indent + 1,
            )


# =========================================================
# 3. STRUCTURE STATISTICS
# =========================================================

def count_sections(sections: list[Section]) -> int:
    """Count all sections recursively."""

    return sum(
        1 + count_sections(section.children)
        for section in sections
    )


def count_content(sections: list[Section]) -> int:
    """Count all content blocks recursively."""

    return sum(
        len(section.content)
        + count_content(section.children)
        for section in sections
    )


# =========================================================
# 4. INSPECT DETECTED HEADING SEQUENCE
# =========================================================

def inspect_heading_sequence(
    pages: list[dict],
) -> None:
    """Print all detected headings in document reading order."""

    print("\n========== DETECTED HEADING SEQUENCE ==========\n")

    for page in pages:

        for block in page.get("blocks", []):

            heading = detect_heading(block)

            if heading is None:
                continue

            print(
                f"Page {page['page_number']} | "
                f"Block {block.get('source_block_number')} | "
                f"Number: {heading.number} | "
                f"Level: {heading.level} | "
                f"Type: {heading.section_type.value}"
            )

            print(f"    Title: {heading.title}")


# =========================================================
# 5. INSPECT SUSPICIOUS BLOCKS
# =========================================================

def inspect_suspicious_blocks(
    pages: list[dict],
    targets: set[tuple[int, int]],
) -> None:
    """
    Inspect selected blocks and their neighboring blocks.

    Displays:
        - Original block text
        - Heading detection result
        - Span formatting
        - Font size
    """

    print("\n========== SUSPICIOUS BLOCK INSPECTION ==========\n")

    for page in pages:

        page_number = page["page_number"]
        blocks = page.get("blocks", [])

        for index, block in enumerate(blocks):

            source_number = block.get("source_block_number")

            if (page_number, source_number) not in targets:
                continue

            print("\n" + "=" * 70)

            print(
                f"PAGE {page_number} | "
                f"BLOCK {source_number}"
            )

            # Inspect the selected block and its neighbors.
            for offset in range(
                max(0, index - 1),
                min(len(blocks), index + 2),
            ):

                current = blocks[offset]

                print(
                    f"\nBlock "
                    f"{current.get('source_block_number')}"
                )

                print(f"Text: {current.get('text', '')}")

                # Show actual heading detection.
                heading = detect_heading(current)

                if heading is None:
                    print("Detected heading: NO")
                else:
                    print(
                        f"Detected heading: YES | "
                        f"Number: {heading.number} | "
                        f"Level: {heading.level} | "
                        f"Type: {heading.section_type.value}"
                    )

                # Show individual span formatting.
                for line in current.get("lines", []):

                    for span in line.get("spans", []):

                        print(
                            f"  Span: {span.get('text', '')!r} | "
                            f"Bold: {span.get('is_bold')} | "
                            f"Italic: {span.get('is_italic')} | "
                            f"Font size: {span.get('font_size')}"
                        )


# =========================================================
# 6. MAIN
# =========================================================

def main() -> None:

    print("Loading normalized document...")

    document = load_normalized_document()

    main_content_pages = [
        page
        for page in document["pages"]
        if page.get("zone") == "main_content"
    ]

    print(
        f"Main content pages: {len(main_content_pages)}"
    )

    # -----------------------------------------------------
    # A. Inspect suspicious numbered provisions
    # -----------------------------------------------------

    inspect_suspicious_blocks(
        main_content_pages,
        {
            (13, 8),   # 3.2.1
            (13, 12),  # 3.2.2
            (16, 17),  # 6.1.1
            (17, 4),   # 6.1.2
        },
    )

    # -----------------------------------------------------
    # B. Inspect heading detection
    # -----------------------------------------------------

    inspect_heading_sequence(main_content_pages)

    # -----------------------------------------------------
    # C. Reconstruct document hierarchy
    # -----------------------------------------------------

    print("\nBuilding document structure...")

    sections = build_sections(main_content_pages)

    print("\n========== RECONSTRUCTED STRUCTURE ==========\n")

    print_section_tree(sections)

    # -----------------------------------------------------
    # D. Print structure statistics
    # -----------------------------------------------------

    print("\n========== STRUCTURE SUMMARY ==========\n")

    print(f"Root sections: {len(sections)}")

    total_sections = count_sections(sections)
    total_content = count_content(sections)

    print(f"Total sections: {total_sections}")
    print(f"Total content blocks: {total_content}")


if __name__ == "__main__":
    main()
