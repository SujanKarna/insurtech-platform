
from dataclasses import dataclass
from pathlib import Path

from config.paths import get_artifact_path, get_document_path

from src.aub_rag.ingestion.downloader import download_gdv_aub
from src.aub_rag.ingestion.extractor import extract_document
from src.aub_rag.ingestion.zone_detector import detect_zones
from src.aub_rag.ingestion.serialization import save_extracted_text


from src.aub_rag.ingestion.normalizer import (
    normalize_extracted_document,
)

from src.aub_rag.models.provenance import DocumentProvenance
from src.aub_rag.models.zone import DocumentZoneRange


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
    Run the GDV AUB 2020 ingestion pipeline.

    Stages:
        1. Download or reuse the source PDF.
        2. Extract the raw PDF structure.
        3. Detect document zones.
        4. Serialize the extracted structure.

    Args:
        force_download: Download the source PDF again even if
            the PDF and provenance file already exist.

    Returns:
        An IngestionResult containing provenance, detected zones,
        output path, and page count.
    """

    print("Starting GDV AUB 2020 ingestion...")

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
        print("Reusing existing source PDF and provenance.")

        provenance = DocumentProvenance.load(
            provenance_path
        )

    else:
        print("Downloading source PDF...")

        provenance = download_gdv_aub()

    # --------------------------------------------------
    # 2. Extract PDF structure
    # --------------------------------------------------

    print("Extracting PDF structure...")

    document = extract_document(provenance)

    page_count = len(document.pages)

    print(
        f"Extraction completed: {page_count} pages."
    )

    # --------------------------------------------------
    # 3. Detect document zones
    # --------------------------------------------------

    print("Detecting document zones...")

    zones = detect_zones(document)

    for zone in zones:
        print(
            f"  {zone.zone.value}: "
            f"pages {zone.start_page}-{zone.end_page} "
            f"({zone.page_count} pages)"
        )

    # --------------------------------------------------
    # 4. Serialize extracted document
    # --------------------------------------------------

    extracted_path = get_artifact_path(
        "gdv_aub",
        "extracted_text",
    )

    print("Saving extracted document structure...")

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

    print("Normalizing extracted document...")

    normalization_result = normalize_extracted_document(
        input_path=extracted_path,
        output_path=normalized_path,
    )

    statistics = normalization_result["normalization"]

    print("Normalization completed successfully.")

    # --------------------------------------------------
    # 6. Pipeline summary
    # --------------------------------------------------

    print("\nIngestion completed successfully.")
    print(f"Extracted JSON: {extracted_path}")
    print(f"Normalized JSON: {normalized_path}")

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