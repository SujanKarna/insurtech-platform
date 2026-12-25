
import json
from collections import Counter

from config.paths import get_artifact_path

from src.aub_rag.structure.content_classifier import (
    classify_content,
)


def load_normalized_document() -> dict:
    """Load the normalized GDV AUB document."""

    path = get_artifact_path(
        "gdv_aub",
        "normalized_text",
    )

    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def main() -> None:

    document = load_normalized_document()

    pages = [
        page
        for page in document["pages"]
        if page["zone"] == "main_content"
    ]

    counts = Counter()

    print("\n========== CONTENT CLASSIFICATION ==========\n")

    for page in pages:

        for block in page["blocks"]:

            text = block.get("text", "").strip()

            if not text:
                continue

            content_type = classify_content(block)

            counts[content_type.value] += 1

            if content_type.value in {
                "EXAMPLE",
                "NOTE",
                "LIST",
                "TABLE",
            }:
                print(
                    f"\nPage {page['page_number']} | "
                    f"Block {block['source_block_number']}"
                )

                print(f"Type: {content_type.value}")
                print(f"Text: {text}")
                print(f"Lines: {len(block.get('lines', []))}")

    print("\n========== CLASSIFICATION SUMMARY ==========\n")

    for content_type, count in sorted(counts.items()):
        print(f"{content_type:<15}: {count}")

    print(f"\nTotal blocks classified: {sum(counts.values())}")


if __name__ == "__main__":
    main()
