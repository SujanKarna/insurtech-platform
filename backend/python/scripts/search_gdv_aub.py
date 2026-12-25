
from src.aub_rag.retrieval.pipeline import RetrievalPipeline


def main() -> None:
    question = "Wo und wann gilt der Versicherungsschutz?"

    retrieval = RetrievalPipeline()

    try:
        print("\n========== SEMANTIC SEARCH ==========")
        print(f"Question: {question}")
        print("Retrieving relevant document chunks...\n")

        results = retrieval.search(
            question=question,
            top_k=5,
        )

        if not results:
            print("No relevant chunks found.")
            return

        print(f"Retrieved {len(results)} chunks.")

        for index, result in enumerate(results, start=1):
            print(f"\n{'=' * 65}")
            print(f"RESULT {index}")
            print(f"{'=' * 65}")

            print(f"Chunk ID: {result['chunk_id']}")
            print(f"Score: {result['score']:.4f}")
            print(f"Section: {result['section_number']}")
            print(f"Title: {result['section_title']}")
            print(
                f"Pages: {result['page_start']} - "
                f"{result['page_end']}"
            )
            print(f"Content types: {result['content_types']}")

            print("\nText:")
            print(result["text"])

        print("\nSemantic retrieval completed successfully.")

    finally:
        retrieval.close()


if __name__ == "__main__":
    main()
