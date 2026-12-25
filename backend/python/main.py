from pathlib import Path

# ============================================================================
# Configuration
# ============================================================================
#
# Centralized paths and document configuration.
# Keeping these values in settings.py avoids hard-coding paths throughout
# the pipeline.
#

from config.settings import (
    GDV_AUB_RAW_PATH,
    GDV_AUB_URL,
    GDV_AUB_CHUNKS_PATH,
    GDV_AUB_EMBEDDINGS_PATH,
)


# ============================================================================
# Extraction
# ============================================================================
#
# Responsible for obtaining the source document and converting the PDF into
# our internal document representation.
#

from aub_rag.ingestion.downloader import download_document
from etl.extract.pdf_extractor import extract_document


# ============================================================================
# Transformation
# ============================================================================
#
# Responsible for understanding the structure of the insurance document
# and converting it into retrieval-friendly chunks.
#

from src.aub_rag.ingestion.zone_detector import detect_zones
from etl.transform.zone_extractor import extract_zone
from etl.transform.structure_analyzer import analyze_structure
from etl.transform.chunker import create_chunks


# ============================================================================
# Models
# ============================================================================
#
# Domain models used by the document-processing pipeline.
#

from aub_rag.models.document_zone import DocumentZone


# ============================================================================
# Load
# ============================================================================
#
# Persist generated chunks as JSONL.
#

from etl.load.chunk_writer import write_chunks_jsonl


# ============================================================================
# Embeddings
# ============================================================================
#
# BGE-M3 is used to transform each chunk into a dense vector representation.
#
# BGEEmbedder
#     -> loads BAAI/bge-m3
#     -> generates normalized 1024-dimensional vectors
#
# embed_chunks
#     -> reads the chunk JSONL
#     -> generates embeddings
#     -> writes enriched embedding JSONL
#

from embedding.embedder import BGEEmbedder
from embedding.embedding_writer import embed_chunks


# ============================================================================
# Vector Store
# ============================================================================
#
# Loads generated embeddings and their metadata into Qdrant.
#

from vector_store.qdrant_loader import QdrantLoader


# ============================================================================
# Inspection Utilities
# ============================================================================

def get_block_preview(block) -> str:
    """
    Return a compact text preview of a raw PDF block.

    This function is only used for development and debugging.
    It does not modify the original block.
    """

    text = ""

    for line in block.lines:

        for span in line.spans:
            text += span.text

    # Collapse multiple whitespace characters.
    text = " ".join(text.split())

    # Keep terminal output manageable.
    if len(text) > 120:
        text = text[:117] + "..."

    return text


def inspect_font_sizes(document) -> None:
    """
    Print font-size and font-style statistics.

    This is useful when developing and debugging the PDF
    structural analyzer.
    """

    font_stats = {}

    for page in document.pages:

        for block in page.blocks:

            for line in block.lines:

                for span in line.spans:

                    key = (
                        round(span.font_size, 2),
                        span.font_name,
                        span.is_bold,
                        span.is_italic,
                    )

                    font_stats[key] = (
                        font_stats.get(key, 0) + 1
                    )

    print("\nFont statistics:")
    print("-" * 100)

    sorted_stats = sorted(
        font_stats.items(),
        key=lambda item: (
            item[0][0],
            item[0][1],
        ),
    )

    for (
        font_size,
        font_name,
        is_bold,
        is_italic,
    ), count in sorted_stats:

        print(
            f"Size={font_size:5.2f} | "
            f"Font={font_name:<30} | "
            f"Bold={str(is_bold):<5} | "
            f"Italic={str(is_italic):<5} | "
            f"Count={count}"
        )

    print("-" * 100)


def inspect_pages(document) -> None:
    """
    Print a compact overview of every extracted page.

    Useful when debugging PDF extraction and zone detection.
    """

    print("\nPage structure:")
    print("=" * 100)

    for page in document.pages:

        print(
            f"\nPAGE {page.page_number}"
        )

        print(
            f"Blocks: {len(page.blocks)}"
        )

        for block_index, block in enumerate(
            page.blocks[:5]
        ):

            text = get_block_preview(block)

            print(
                f"  Block {block_index}: {text}"
            )

        if len(page.blocks) > 5:

            print(
                f"  ... "
                f"{len(page.blocks) - 5} more blocks"
            )

    print("\n" + "=" * 100)


def print_structure(
    sections,
    indent: int = 0,
) -> None:
    """
    Recursively print the detected document hierarchy.

    Example:

        [L1] 1 Was ist versichert?
          [L2] 1.1 Grundsatz
          [L2] 1.2 Geltungsbereich
            ...
    """

    for section in sections:

        prefix = "  " * indent

        print(
            f"{prefix}"
            f"[L{section.level}] "
            f"{section.number} "
            f"{section.title}"
            f" (page {section.page_number})"
        )

        if section.content:

            print(
                f"{prefix}  "
                f"Content blocks: "
                f"{len(section.content)}"
            )

        if section.children:

            print_structure(
                section.children,
                indent + 1,
            )


def inspect_chunks(
    chunks,
    limit: int = 10,
) -> None:
    """
    Print a small sample of generated chunks.

    Useful for validating that the chunker preserved the
    document hierarchy and metadata correctly.
    """

    print("\nChunk preview:")
    print("=" * 100)

    for chunk in chunks[:limit]:

        print(
            f"\nChunk ID    : {chunk.chunk_id}"
        )

        print(
            f"Index      : {chunk.chunk_index}"
        )

        print(
            f"Pages      : "
            f"{chunk.page_start}-{chunk.page_end}"
        )

        print(
            f"Section    : "
            f"{chunk.section_number}"
        )

        print(
            f"Title      : "
            f"{chunk.section_title}"
        )

        print(
            "Path       :"
        )

        for path_item in chunk.section_path:

            print(
                f"  → {path_item}"
            )

        print(
            f"Text chars : {len(chunk.text)}"
        )

        print(
            "Text:"
        )

        print(
            chunk.text[:1000]
        )

        print("-" * 100)


# ============================================================================
# Document Statistics
# ============================================================================

def calculate_document_statistics(document) -> dict:
    """
    Calculate basic extraction statistics.

    Returns:
        Dictionary containing page, block, line and span counts.
    """

    total_blocks = 0
    total_lines = 0
    total_spans = 0

    for page in document.pages:

        total_blocks += len(page.blocks)

        for block in page.blocks:

            total_lines += len(block.lines)

            for line in block.lines:

                total_spans += len(line.spans)

    return {
        "pages": len(document.pages),
        "blocks": total_blocks,
        "lines": total_lines,
        "spans": total_spans,
    }


# ============================================================================
# Pipeline
# ============================================================================

def run_pipeline() -> None:
    """
    Run the complete insurance document ingestion pipeline.

    Pipeline:

        1. Download source document
        2. Extract PDF
        3. Detect document zones
        4. Extract MAIN_CONTENT
        5. Analyze document structure
        6. Create structure-aware chunks
        7. Persist chunks
        8. Generate BGE-M3 embeddings
        9. Load embeddings into Qdrant

    The resulting Qdrant collection is consumed later by the
    Spring Boot RAG backend for semantic retrieval.
    """

    print("\n" + "=" * 80)
    print("Starting InsurTech document ingestion pipeline")
    print("=" * 80)


    # ========================================================================
    # STEP 1 - Download source document
    # ========================================================================

    print("\n[1/9] Downloading GDV AUB document...")

    provenance = download_document(
        url=GDV_AUB_URL,
        destination=GDV_AUB_RAW_PATH,
    )

    print(
        f"Document : {provenance.file_name}"
    )

    print(
        f"Location : {provenance.file_path}"
    )

    print(
        f"Size     : {provenance.file_size} bytes"
    )

    print(
        f"SHA-256  : {provenance.sha256}"
    )


    # ========================================================================
    # STEP 2 - Extract PDF
    # ========================================================================

    print("\n[2/9] Extracting PDF...")

    document = extract_document(
        provenance=provenance,
    )

    statistics = calculate_document_statistics(
        document
    )

    print(
        f"Pages extracted : "
        f"{statistics['pages']}"
    )

    print(
        f"Blocks extracted: "
        f"{statistics['blocks']}"
    )

    print(
        f"Lines extracted : "
        f"{statistics['lines']}"
    )

    print(
        f"Spans extracted : "
        f"{statistics['spans']}"
    )

    # ------------------------------------------------------------------------
    # Optional development inspection
    # ------------------------------------------------------------------------
    #
    # Uncomment these while debugging PDF extraction.
    #
    # inspect_font_sizes(document)
    # inspect_pages(document)


    # ========================================================================
    # STEP 3 - Detect document zones
    # ========================================================================

    print("\n[3/9] Detecting document zones...")

    zones = detect_zones(
        document
    )

    print("\nDetected document zones:")
    print("=" * 60)

    for zone in zones:

        print(
            f"{zone.zone.value:<15} "
            f"Pages {zone.start_page}-{zone.end_page} "
            f"({zone.page_count} pages)"
        )

    print("=" * 60)


    # ========================================================================
    # STEP 4 - Extract MAIN_CONTENT
    # ========================================================================

    print("\n[4/9] Extracting main content...")

    main_content = extract_zone(
        document,
        DocumentZone.MAIN_CONTENT,
    )

    print(
        f"Main content pages : "
        f"{main_content.page_count}"
    )

    print(
        f"First page         : "
        f"{main_content.start_page}"
    )

    print(
        f"Last page          : "
        f"{main_content.end_page}"
    )

    # ------------------------------------------------------------------------
    # Optional page-level inspection
    # ------------------------------------------------------------------------
    #
    # for page in main_content.pages:
    #
    #     print(
    #         f"Page {page.page_number}: "
    #         f"{len(page.blocks)} blocks"
    #     )


    # ========================================================================
    # STEP 5 - Analyze document structure
    # ========================================================================

    print(
        "\n[5/9] Analyzing main-content structure..."
    )

    structured_document = analyze_structure(
        main_content
    )

    print("\nDetected document structure:")
    print("=" * 100)

    print_structure(
        structured_document.sections
    )

    print("=" * 100)


    # ========================================================================
    # STEP 6 - Create structure-aware chunks
    # ========================================================================
    #
    # Instead of splitting the document purely by character count,
    # the chunker uses the detected insurance-document hierarchy.
    #
    # This allows each vector to retain metadata such as:
    #
    #   - section number
    #   - section title
    #   - section path
    #   - page range
    #   - source block indices
    #
    # This metadata will later be returned together with Qdrant
    # search results and can be used by the Spring Boot RAG service.
    #

    print(
        "\n[6/9] Creating structure-aware chunks..."
    )

    chunks = create_chunks(
        structured_document,
        document_id="gdv_aub",
    )

    print(
        f"Chunks created: {len(chunks)}"
    )

    # ------------------------------------------------------------------------
    # Optional chunk inspection
    # ------------------------------------------------------------------------
    #
    # Uncomment this when validating the chunking strategy.
    #
    # inspect_chunks(
    #     chunks,
    #     limit=10,
    # )


    # ========================================================================
    # STEP 7 - Persist chunks
    # ========================================================================
    #
    # The chunk JSONL is an intermediate artifact.
    #
    # It is deliberately stored before embedding generation so that:
    #
    #   PDF processing
    #       ↓
    #   chunk generation
    #
    # is separated from:
    #
    #   embedding generation
    #
    # This makes the ingestion pipeline easier to debug and reproduce.
    #

    print(
        "\n[7/9] Saving document chunks..."
    )

    chunks_path = write_chunks_jsonl(
        chunks=chunks,
        output_path=GDV_AUB_CHUNKS_PATH,
    )

    print(
        f"Chunks saved : {len(chunks)}"
    )

    print(
        f"Output file  : {chunks_path}"
    )


    # ========================================================================
    # STEP 8 - Generate embeddings
    # ========================================================================
    #
    # BGE-M3 converts every chunk into a normalized dense vector.
    #
    # The embedding_writer preserves all original chunk metadata and adds:
    #
    #   - embedding
    #   - embedding_model
    #   - embedding_dimension
    #
    # The resulting JSONL is then ready for Qdrant ingestion.
    #

    print(
        "\n[8/9] Generating BGE-M3 embeddings..."
    )

    embedder = BGEEmbedder()

    embeddings_path = embed_chunks(
        chunks_path=chunks_path,
        output_path=GDV_AUB_EMBEDDINGS_PATH,
        embedder=embedder,
        batch_size=8,
    )

    print(
        f"Embeddings saved : "
        f"{embeddings_path}"
    )

    print(
        f"Embedding model  : "
        f"{embedder.model_name}"
    )

    print(
        f"Embedding size   : "
        f"{embedder.dimension}"
    )


    # ========================================================================
    # STEP 9 - Load embeddings into Qdrant
    # ========================================================================
    #
    # The Qdrant loader converts each embedding record into a Qdrant
    # PointStruct containing:
    #
    #   vector
    #       -> BGE-M3 embedding
    #
    #   payload
    #       -> chunk text + document metadata
    #
    # This creates the searchable vector store used by the RAG backend.
    #

    print(
        "\n[9/9] Loading embeddings into Qdrant..."
    )

    loader = QdrantLoader()

    count = loader.load_jsonl(
        jsonl_path=embeddings_path,
    )

    print(
        f"Vector ingestion completed: "
        f"{count} chunks."
    )


    # ========================================================================
    # Pipeline finished
    # ========================================================================

    print("\n" + "=" * 80)
    print("InsurTech ingestion pipeline completed successfully.")
    print("=" * 80)

    print(
        "\nPipeline summary:"
    )

    print(
        f"  Document       : {provenance.file_name}"
    )

    print(
        f"  Pages          : {statistics['pages']}"
    )

    print(
        f"  Chunks         : {len(chunks)}"
    )

    print(
        f"  Embedding model: {embedder.model_name}"
    )

    print(
        f"  Vector size    : {embedder.dimension}"
    )

    print(
        f"  Qdrant vectors : {count}"
    )

    print()


# ============================================================================
# Entry Point
# ============================================================================

if __name__ == "__main__":
    run_pipeline()
