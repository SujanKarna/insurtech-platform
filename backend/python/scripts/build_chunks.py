
import logging

from src.aub_rag.chunking.pipeline import run_chunking_pipeline


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    result = run_chunking_pipeline()

    print("\nChunking summary")
    print("----------------")
    print(f"Total chunks: {result.chunk_count}")
    print(f"Total chunk text: {result.total_characters:,} characters")
    print(f"Average chunk size: {result.average_chunk_size:.2f} characters")
    print(f"Minimum chunk size: {result.minimum_chunk_size} characters")
    print(f"Maximum chunk size: {result.maximum_chunk_size} characters")
    print(f"Output file: {result.output_path}")


if __name__ == "__main__":
    main()
