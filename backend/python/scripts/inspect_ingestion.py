
import json

from config.paths import get_artifact_path


def inspect_extraction(input_path) -> None:
    """Inspect an existing extracted document JSON."""

    if not input_path.is_file():
        raise FileNotFoundError(
            f"Extracted document not found: {input_path}. "
            "Run the ingestion pipeline first."
        )

    with input_path.open("r", encoding="utf-8") as file:
        document = json.load(file)

    pages = document["pages"]

    total_blocks = 0
    total_lines = 0
    total_spans = 0

    for page in pages:
        blocks = page.get("blocks", [])
        total_blocks += len(blocks)

        for block in blocks:
            lines = block.get("lines", [])
            total_lines += len(lines)

            for line in lines:
                total_spans += len(line.get("spans", []))

    print("\n========== EXTRACTION RESULTS ==========")
    print(f"Pages: {len(pages)}")
    print(f"Blocks: {total_blocks}")
    print(f"Lines: {total_lines}")
    print(f"Spans: {total_spans}")

    print("\n========== DOCUMENT ZONES ==========")

    for zone in document.get("zones", []):
        print(
            f"{zone['zone']}: "
            f"pages {zone['start_page']}-{zone['end_page']}"
        )

    print("\n========== PAGE TEXT SAMPLES ==========")

    for page in pages[:3]:
        print(f"\n--- Page {page['page_number']} ---")

        for block in page.get("blocks", []):
            for line in block.get("lines", []):
                text = "".join(
                    span.get("text", "")
                    for span in line.get("spans", [])
                )

                if text.strip():
                    print(text)


def main() -> None:
    """Inspect the previously generated extracted document."""

    input_path = get_artifact_path(
        "gdv_aub",
        "extracted_text",
    )

    inspect_extraction(input_path)


if __name__ == "__main__":
    main()
