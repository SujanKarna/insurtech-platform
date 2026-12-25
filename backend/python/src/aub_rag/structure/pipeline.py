
import json
import logging
from pathlib import Path
from typing import Any

from config.paths import get_artifact_path

from src.aub_rag.models.document_section import DocumentSection
from src.aub_rag.structure.structure_builder import (
    build_document_structure,
)


logger = logging.getLogger(__name__)


def run_structure_pipeline(
    normalized_path: Path | None = None,
) -> DocumentSection:
    """
    Run the document structure reconstruction pipeline.

    Stages:
        1. Locate the normalized document.
        2. Load the normalized JSON.
        3. Reconstruct the document hierarchy.
        4. Validate and summarize the result.

    Args:
        normalized_path: Optional path to a normalized JSON file.
            Defaults to the configured GDV AUB normalized artifact.

    Returns:
        A DocumentSection containing the reconstructed hierarchy.
    """

    # 1. Resolve input path
    if normalized_path is None:
        normalized_path = get_artifact_path(
            "gdv_aub",
            "normalized_text",
        )

    normalized_path = Path(normalized_path)

    if not normalized_path.is_file():
        raise FileNotFoundError(
            f"Normalized document not found: {normalized_path}"
        )

    logger.info(
        "Loading normalized document: %s",
        normalized_path,
    )

    # 2. Load normalized JSON
    try:
        with normalized_path.open("r", encoding="utf-8") as file:
            normalized_document: dict[str, Any] = json.load(file)

    except json.JSONDecodeError as error:
        raise ValueError(
            f"Invalid normalized JSON document: {normalized_path}"
        ) from error

    if not isinstance(normalized_document, dict):
        raise ValueError(
            "Normalized JSON must contain a JSON object."
        )

    # 3. Reconstruct document structure
    logger.info("Reconstructing document structure...")

    document_structure = build_document_structure(
        normalized_document
    )

    # 4. Validate reconstructed structure
    if not document_structure.sections:
        raise ValueError(
            "Structure reconstruction produced no sections."
        )

    section_count = _count_sections(
        document_structure.sections
    )

    content_count = _count_content(
        document_structure.sections
    )

    if section_count == 0:
        raise ValueError(
            "Structure reconstruction produced no sections."
        )

    logger.info(
        "Structure reconstruction completed successfully."
    )
    logger.info(
        "Document ID: %s",
        document_structure.document_id,
    )
    logger.info(
        "Pages processed: %d",
        document_structure.page_count,
    )
    logger.info(
        "Root sections: %d",
        len(document_structure.sections),
    )
    logger.info(
        "Total sections: %d",
        section_count,
    )
    logger.info(
        "Total content objects: %d",
        content_count,
    )

    return document_structure


def _count_sections(sections: list) -> int:
    """Count all sections recursively."""

    total = 0

    for section in sections:
        total += 1
        total += _count_sections(section.children)

    return total


def _count_content(sections: list) -> int:
    """Count all content objects recursively."""

    total = 0

    for section in sections:
        total += len(section.content)
        total += _count_content(section.children)

    return total
