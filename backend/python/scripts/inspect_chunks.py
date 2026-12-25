
import argparse
import logging
from collections import Counter, defaultdict
from typing import Sequence

from config.paths import get_artifact_path

from src.aub_rag.models.chunk import DocumentChunk
from src.aub_rag.chunking.serialization import load_chunks


DEFAULT_MAX_CHUNK_CHARS = 1000

logger = logging.getLogger(__name__)


def load_chunk_artifact() -> list[DocumentChunk]:
    """Load the persisted GDV AUB chunk artifact."""

    path = get_artifact_path(
        "gdv_aub",
        "chunks",
    )

    logger.info("Loading chunk artifact: %s", path)

    return load_chunks(path)


# --------------------------------------------------
# 3. Inspect general chunk statistics
# --------------------------------------------------

def inspect_chunk_statistics(
    chunks: Sequence[DocumentChunk],
) -> None:
    """Display general chunk statistics."""

    print("\n========== CHUNK STATISTICS ==========")

    if not chunks:
        print("No chunks were found.")
        return

    sizes = [len(chunk.text) for chunk in chunks]

    average_size = sum(sizes) / len(sizes)

    print(f"Total chunks: {len(chunks)}")
    print(f"Average size: {average_size:.2f} characters")
    print(f"Minimum size: {min(sizes)} characters")
    print(f"Maximum size: {max(sizes)} characters")
    print(f"Total chunk text: {sum(sizes)} characters")

    ranges = {
        "0-250": 0,
        "251-500": 0,
        "501-750": 0,
        "751-1000": 0,
        "1001+": 0,
    }

    for size in sizes:
        if size <= 250:
            ranges["0-250"] += 1
        elif size <= 500:
            ranges["251-500"] += 1
        elif size <= 750:
            ranges["501-750"] += 1
        elif size <= 1000:
            ranges["751-1000"] += 1
        else:
            ranges["1001+"] += 1

    print("\nChunk size distribution:")

    for label, count in ranges.items():
        percentage = count / len(chunks) * 100

        print(
            f"  {label:>10}: {count:>4} "
            f"({percentage:.1f}%)"
        )


# --------------------------------------------------
# 4. Inspect chunks by document part
# --------------------------------------------------

def inspect_chunks_by_part(
    chunks: Sequence[DocumentChunk],
) -> None:
    """Count chunks belonging to each document part."""

    part_counts = Counter(
        chunk.part_title or "Unknown"
        for chunk in chunks
    )

    print("\n========== CHUNKS BY DOCUMENT PART ==========")

    for part_title, count in part_counts.items():
        print(f"{part_title}: {count}")


# --------------------------------------------------
# 5. Inspect chunks by section
# --------------------------------------------------

def inspect_chunks_by_section(
    chunks: Sequence[DocumentChunk],
) -> None:
    """Show the number of chunks generated per section."""

    section_counts = defaultdict(int)

    for chunk in chunks:
        section_key = (
            chunk.section_number or "Unnumbered",
            chunk.section_title or "Unknown",
        )

        section_counts[section_key] += 1

    print("\n========== CHUNKS BY SECTION ==========")

    for (number, title), count in section_counts.items():
        print(f"{number} {title}: {count} chunks")


# --------------------------------------------------
# 6. Inspect content types
# --------------------------------------------------

def inspect_content_types(
    chunks: Sequence[DocumentChunk],
) -> None:
    """Count chunks containing each content type."""

    content_type_counts = Counter()

    for chunk in chunks:
        content_type_counts.update(set(chunk.content_types))

    print("\n========== CONTENT TYPES ==========")

    for content_type, count in content_type_counts.most_common():
        print(f"{content_type}: {count} chunks")


# --------------------------------------------------
# 7. Validate chunk metadata
# --------------------------------------------------

def inspect_chunk_warnings(
    chunks: Sequence[DocumentChunk],
    max_chunk_chars: int,
) -> None:
    """Check chunk identity, content and provenance metadata."""

    print("\n========== CHUNK VALIDATION ==========")

    warnings = []

    chunk_ids = [chunk.chunk_id for chunk in chunks]

    if len(chunk_ids) != len(set(chunk_ids)):
        warnings.append("Duplicate chunk IDs detected.")

    chunk_indices = [chunk.chunk_index for chunk in chunks]

    if sorted(chunk_indices) != list(range(len(chunks))):
        warnings.append(
            "Chunk indices are missing, duplicated or non-sequential."
        )

    for chunk in chunks:

        if not chunk.chunk_id:
            warnings.append("A chunk has an empty chunk ID.")

        if not chunk.text.strip():
            warnings.append(f"{chunk.chunk_id}: empty text.")

        if not chunk.document_id:
            warnings.append(f"{chunk.chunk_id}: missing document ID.")

        if not chunk.section_path:
            warnings.append(f"{chunk.chunk_id}: missing section path.")

        if not chunk.content_types:
            warnings.append(f"{chunk.chunk_id}: missing content types.")

        if chunk.page_start is None or chunk.page_end is None:
            warnings.append(f"{chunk.chunk_id}: missing page references.")

        elif chunk.page_start > chunk.page_end:
            warnings.append(f"{chunk.chunk_id}: invalid page range.")

        if len(chunk.text) > max_chunk_chars:
            warnings.append(
                f"{chunk.chunk_id}: oversized chunk "
                f"({len(chunk.text)} characters)."
            )

    if not warnings:
        print("No validation warnings.")
        return

    for warning in warnings:
        print(f"WARNING: {warning}")

    print(f"\nTotal warnings: {len(warnings)}")


# --------------------------------------------------
# 8. Inspect individual chunks
# --------------------------------------------------

def inspect_individual_chunks(
    chunks: Sequence[DocumentChunk],
    limit: int | None = None,
    show_text: bool = True,
) -> None:
    """Display individual chunk metadata and text."""

    print("\n========== INDIVIDUAL CHUNKS ==========")

    selected_chunks = chunks if limit is None else chunks[:limit]

    for chunk in selected_chunks:

        print("\n" + "=" * 75)

        print(f"Chunk ID: {chunk.chunk_id}")
        print(f"Chunk index: {chunk.chunk_index}")
        print(f"Character count: {len(chunk.text)}")
        print(f"Document ID: {chunk.document_id}")
        print(f"Part: {chunk.part_title}")

        print(
            f"Section: {chunk.section_number} "
            f"{chunk.section_title}"
        )

        print(f"Section path: {' > '.join(chunk.section_path)}")

        print(f"Content types: {', '.join(chunk.content_types)}")

        print(
            f"Source pages: {chunk.page_start}-{chunk.page_end}"
        )

        if show_text:
            print("\nText:")
            print("-" * 75)
            print(chunk.text)

    if limit is not None and len(chunks) > limit:
        print(
            f"\nShowing {len(selected_chunks)} of "
            f"{len(chunks)} chunks."
        )


# --------------------------------------------------
# 9. Main execution
# --------------------------------------------------

def main() -> None:

    parser = argparse.ArgumentParser(
        description="Inspect persisted GDV AUB document chunks."
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help="Maximum number of individual chunks to display.",
    )

    parser.add_argument(
        "--show-all",
        action="store_true",
        help="Display every generated chunk.",
    )

    parser.add_argument(
        "--no-text",
        action="store_true",
        help="Display metadata without chunk text.",
    )

    parser.add_argument(
        "--max-chars",
        type=int,
        default=DEFAULT_MAX_CHUNK_CHARS,
        help="Target chunk size used for validation.",
    )

    args = parser.parse_args()

    if args.limit < 0:
        parser.error("--limit cannot be negative.")

    if args.max_chars <= 0:
        parser.error("--max-chars must be greater than zero.")

    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s | %(message)s",
    )

    # Load persisted chunks.
    chunks = load_chunk_artifact()

    print("\nChunk artifact information")
    print("==========================")
    print(f"Total chunks loaded: {len(chunks)}")

    # Inspect results.
    inspect_chunk_statistics(chunks)
    inspect_chunks_by_part(chunks)
    inspect_chunks_by_section(chunks)
    inspect_content_types(chunks)

    inspect_chunk_warnings(
        chunks,
        max_chunk_chars=args.max_chars,
    )

    inspect_individual_chunks(
        chunks,
        limit=None if args.show_all else args.limit,
        show_text=not args.no_text,
    )


if __name__ == "__main__":
    main()
