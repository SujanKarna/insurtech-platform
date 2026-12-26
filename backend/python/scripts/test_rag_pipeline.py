from src.aub_rag.generation.pipeline import RAGPipeline


def main() -> None:

    rag = RAGPipeline()

    question = "Wo und wann gilt der Versicherungsschutz?"
    
    response_language = "English"

    try:
        print("\n========== RAG QUERY ==========")
        print(f"Question: {question}")

        print("\nRetrieving documents and generating answer...\n")

        result = rag.answer(
            question=question,
            response_language=response_language,
            top_k=5,
        )

        print("\n========== GENERATED ANSWER ==========")
        print(result["answer"])

        print("\n========== SOURCE REFERENCES ==========")

        for source in result["sources"]:

            print(f"\nSource {source['source_id']}")
            print(f"Chunk ID: {source['chunk_id']}")
            print(f"Section: {source['section_number']}")
            print(f"Title: {source['section_title']}")
            print(
                f"Pages: {source['page_start']} - "
                f"{source['page_end']}"
            )
            print(f"Score: {source['score']:.4f}")

        print("\nRAG pipeline completed successfully.")

    finally:
        rag.close()


if __name__ == "__main__":
    main()