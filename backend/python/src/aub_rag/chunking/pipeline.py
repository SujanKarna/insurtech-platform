
import logging
from dataclasses import dataclass
from pathlib import Path

from config.paths import get_artifact_path

from src.aub_rag.chunking.chunk_builder import build_chunks
from src.aub_rag.chunking.serialization import save_chunks

from src.aub_rag.models.chunk import DocumentChunk
from src.aub_rag.structure.pipeline import run_structure_pipeline


logger = logging.getLogger(__name__)


@dataclass
class ChunkingResult:
    """Summary of a completed document chunking workflow."""

    chunks: list[DocumentChunk]
    output_path: Path
    chunk_count: int
    total_characters: int
    average_chunk_size: float
    minimum_chunk_size: int
    maximum_chunk_size: int


def run_chunking_pipeline(
    max_chunk_chars: int = 1000,
) -> ChunkingResult:
    """
    Run the document structure and chunking workflow.

    Stages:
        1. Reconstruct the document structure.
        2. Build structure-aware chunks.
        3. Save the generated chunks as JSONL.

    The reconstructed structure is passed directly to
    the chunk builder in memory. It is not persisted.

    Args:
        max_chunk_chars: Target maximum chunk size in characters.

    Returns:
        A ChunkingResult containing the generated chunks,
        output path, and chunking statistics.
    """

    logger.info("Starting GDV AUB 2020 chunking pipeline.")

    # --------------------------------------------------
    # 1. Reconstruct document structure
    # --------------------------------------------------

    logger.info("Running document structure pipeline.")

    document_structure = run_structure_pipeline()

    logger.info(
        "Received document structure with %d root sections.",
        len(document_structure.sections),
    )

    # --------------------------------------------------
    # 2. Build chunks
    # --------------------------------------------------

    logger.info(
        "Building document chunks with a target size of %d characters.",
        max_chunk_chars,
    )

    chunks = build_chunks(
        root_sections=document_structure.sections,
        document_id=document_structure.document_id,
        max_chunk_chars=max_chunk_chars,
    )

    if not chunks:
        raise ValueError(
            "Chunking completed but no chunks were generated."
        )

    # --------------------------------------------------
    # 3. Calculate chunk statistics
    # --------------------------------------------------

    chunk_sizes = [
        len(chunk.text)
        for chunk in chunks
    ]

    chunk_count = len(chunks)
    total_characters = sum(chunk_sizes)
    average_chunk_size = total_characters / chunk_count
    minimum_chunk_size = min(chunk_sizes)
    maximum_chunk_size = max(chunk_sizes)

    # --------------------------------------------------
    # 4. Save chunks
    # --------------------------------------------------

    output_path = get_artifact_path(
        "gdv_aub",
        "chunks",
    )

    logger.info(
        "Saving %d chunks to: %s",
        chunk_count,
        output_path,
    )

    save_chunks(
        chunks=chunks,
        output_path=output_path,
    )

    logger.info("Chunking pipeline completed successfully.")
    logger.info("Total chunks: %d", chunk_count)
    logger.info("Total chunk text: %d characters", total_characters)
    logger.info("Average chunk size: %.2f characters", average_chunk_size)
    logger.info("Minimum chunk size: %d characters", minimum_chunk_size)
    logger.info("Maximum chunk size: %d characters", maximum_chunk_size)

    return ChunkingResult(
        chunks=chunks,
        output_path=output_path,
        chunk_count=chunk_count,
        total_characters=total_characters,
        average_chunk_size=average_chunk_size,
        minimum_chunk_size=minimum_chunk_size,
        maximum_chunk_size=maximum_chunk_size,
    )
