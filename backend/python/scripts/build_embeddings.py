
import logging

from src.aub_rag.embeddings.pipeline import run_embedding_pipeline


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )

    output_path = run_embedding_pipeline()

    print("\nEmbedding generation completed.")
    print(f"Output: {output_path}")


if __name__ == "__main__":
    main()
