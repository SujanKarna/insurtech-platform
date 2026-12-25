
import argparse
import logging

from src.aub_rag.ingestion.pipeline import run_ingestion_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the GDV AUB 2020 ingestion pipeline."
    )

    parser.add_argument(
        "--force-download",
        action="store_true",
        help="Download the source PDF again instead of reusing it.",
    )

    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    result = run_ingestion_pipeline(
        force_download=args.force_download,
    )

    print("\nIngestion summary")
    print("-----------------")
    print(f"Pages processed: {result.page_count}")
    print(f"Zones detected: {len(result.zones)}")
    print(f"Extracted JSON: {result.extracted_path}")
    print(f"Normalized JSON: {result.normalized_path}")
    print(
        f"Running headers removed: "
        f"{result.running_headers_removed}"
    )
    print(
        f"Duplicate lines removed: "
        f"{result.duplicate_lines_removed}"
    )


if __name__ == "__main__":
    main()
