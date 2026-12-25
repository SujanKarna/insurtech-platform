
from config.paths import get_document_path, get_artifact_path

from src.aub_rag.ingestion.downloader import download_gdv_aub
from src.aub_rag.ingestion.extractor import extract_document
from src.aub_rag.models.provenance import DocumentProvenance
from src.aub_rag.ingestion.serialization import save_extracted_text

def get_document_provenance() -> DocumentProvenance:
    """Load existing provenance or download the source PDF."""

    document_path = get_document_path("gdv_aub")
    provenance_path = get_artifact_path("gdv_aub", "provenance")

    if document_path.is_file() and provenance_path.is_file():
        print("Using existing downloaded document.")
        return DocumentProvenance.load(provenance_path)

    print("Downloading GDV AUB 2020...")
    return download_gdv_aub()


def inspect_extraction(document) -> None:
    """Display statistics and samples from extracted content."""

    total_blocks = 0
    total_lines = 0
    total_spans = 0

    print("\n========== EXTRACTION RESULTS ==========")

    print(f"Pages: {len(document.pages)}")

    for page in document.pages:
        total_blocks += len(page.blocks)

        for block in page.blocks:
            total_lines += len(block.lines)

            for line in block.lines:
                total_spans += len(line.spans)

    print(f"Blocks: {total_blocks}")
    print(f"Lines: {total_lines}")
    print(f"Spans: {total_spans}")

    print("\n========== PAGE TEXT SAMPLES ==========")

    for page in document.pages[:3]:
        print(f"\n--- Page {page.page_number} ---")

        for block in page.blocks:
            for line in block.lines:
                text = "".join(
                    span.text for span in line.spans
                )

                if text.strip():
                    print(text)


def main() -> None:
    """Run and inspect the current ingestion stages."""

    provenance = get_document_provenance()

    print("\n========== DOCUMENT PROVENANCE ==========")
    print(f"Name: {provenance.file_name}")
    print(f"Size: {provenance.file_size:,} bytes")
    print(f"SHA-256: {provenance.sha256}")
    print(f"Source: {provenance.source_url}")
    print(f"Downloaded: {provenance.downloaded_at}")

    print("\nExtracting PDF...")
    document = extract_document(provenance)

    output_path = get_artifact_path(
        "gdv_aub",
        "extracted_text",
    )

    save_extracted_text(document, output_path)

    print(f"Extracted text saved to: {output_path}")

    inspect_extraction(document)


if __name__ == "__main__":
    main()
