
import logging
from dataclasses import dataclass
from pathlib import Path

from config.paths import get_artifact_path, get_document_path

from src.aub_rag.ingestion.downloader import download_gdv_aub
from src.aub_rag.ingestion.extractor import extract_document
from src.aub_rag.ingestion.normalizer import (
    normalize_extracted_document,
)
from src.aub_rag.ingestion.serialization import save_extracted_text
from src.aub_rag.ingestion.zone_detector import detect_zones

from src.aub_rag.models.provenance import DocumentProvenance
from src.aub_rag.models.zone import DocumentZoneRange


logger = logging.getLogger(__name__)


@dataclass
class IngestionResult:
    """Summary of a completed document ingestion."""

    provenance: DocumentProvenance
    zones: list[DocumentZoneRange]
    extracted_path: Path
    normalized_path: Path
    page_count: int
    running_headers_removed: int
    duplicate_lines_removed: int


def run_ingestion_pipeline(
    force_download: bool = False,
) -> IngestionResult:
    """
    Run the GDV AUB 2020 document ingestion workflow.

    Stages:
        1. Download or reuse the source PDF.
        2. Extract the raw PDF structure.
        3. Detect document zones.
        4. Serialize the extracted structure.
        5. Normalize the extracted document.

    Args:
        force_download: Download the source PDF again instead
            of reusing the existing PDF and provenance.

    Returns:
        An IngestionResult containing document provenance,
        detected zones, generated artifact paths, and
        normalization statistics.
    """

    logger.info("Starting GDV AUB 2020 ingestion.")

    # --------------------------------------------------
    # 1. Download or reuse source document
    # --------------------------------------------------

    document_path = get_document_path("gdv_aub")
    provenance_path = get_artifact_path(
        "gdv_aub",
        "provenance",
    )

    if (
        not force_download
        and document_path.is_file()
        and provenance_path.is_file()
    ):
        logger.info("Reusing existing source PDF and provenance.")

        provenance = DocumentProvenance.load(
            provenance_path
        )

    else:
        logger.info("Downloading source PDF.")

        provenance = download_gdv_aub()

    # --------------------------------------------------
    # 2. Extract PDF structure
    # --------------------------------------------------

    logger.info("Extracting PDF structure.")

    document = extract_document(provenance)
    page_count = len(document.pages)

    logger.info(
        "Extraction completed: %d pages.",
        page_count,
    )

    # --------------------------------------------------
    # 3. Detect document zones
    # --------------------------------------------------

    logger.info("Detecting document zones.")

    zones = detect_zones(document)

    for zone in zones:
        logger.info(
            "%s: pages %d-%d (%d pages).",
            zone.zone.value,
            zone.start_page,
            zone.end_page,
            zone.page_count,
        )

    # --------------------------------------------------
    # 4. Serialize extracted document
    # --------------------------------------------------

    extracted_path = get_artifact_path(
        "gdv_aub",
        "extracted_text",
    )

    logger.info("Saving extracted document structure.")

    save_extracted_text(
        document=document,
        zones=zones,
        output_path=extracted_path,
    )

    # --------------------------------------------------
    # 5. Normalize extracted document
    # --------------------------------------------------

    normalized_path = get_artifact_path(
        "gdv_aub",
        "normalized_text",
    )

    logger.info("Normalizing extracted document.")

    normalization_result = normalize_extracted_document(
        input_path=extracted_path,
        output_path=normalized_path,
    )

    statistics = normalization_result["normalization"]

    logger.info("Normalization completed successfully.")
    logger.info("Ingestion completed successfully.")

    return IngestionResult(
        provenance=provenance,
        zones=zones,
        extracted_path=extracted_path,
        normalized_path=normalized_path,
        page_count=page_count,
        running_headers_removed=statistics[
            "running_headers_removed"
        ],
        duplicate_lines_removed=statistics[
            "duplicate_lines_removed"
        ],
    )
