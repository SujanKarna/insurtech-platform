
from src.aub_rag.generation.ollama_provider import OllamaLLMProvider

from src.aub_rag.generation.prompt import (
    SYSTEM_PROMPT,
    build_user_prompt,
    format_context,
)

from src.aub_rag.retrieval.pipeline import RetrievalPipeline

from config.settings import get_setting


class RAGPipeline:
    """Retrieve relevant document chunks and generate grounded answers."""

    SUPPORTED_LANGUAGES = {"English", "German"}

    def __init__(self) -> None:
        self.retrieval = RetrievalPipeline()

        self.llm = OllamaLLMProvider(
            base_url=get_setting("llm", "base_url"),
            model_name=get_setting("llm", "model_name"),
            temperature=get_setting("llm", "temperature"),
            num_predict=get_setting("llm", "num_predict"),
            keep_alive=get_setting("llm", "keep_alive"),
            timeout_seconds=get_setting(
                "llm",
                "request_timeout_seconds",
            ),
        )

    def answer(
        self,
        question: str,
        response_language: str = "English",
        top_k: int = 5,
        score_threshold: float | None = None,
    ) -> dict:
        """Retrieve context and generate a grounded answer."""

        if not isinstance(question, str) or not question.strip():
            raise ValueError("Question must not be empty.")

        if not isinstance(top_k, int) or isinstance(top_k, bool) or top_k <= 0:
            raise ValueError("top_k must be a positive integer.")

        if not isinstance(response_language, str):
            raise ValueError("Response language must be a string.")

        response_language = response_language.strip().capitalize()

        if response_language not in self.SUPPORTED_LANGUAGES:
            raise ValueError(
                "Supported response languages are English and German."
            )

        question = question.strip()

        retrieved_chunks = self.retrieval.search(
            question=question,
            top_k=top_k,
            score_threshold=score_threshold,
        )

        # Handle empty retrieval in the selected language.
        if not retrieved_chunks:
            fallback_messages = {
                "English": (
                    "The question cannot be reliably answered "
                    "based on the available document excerpts."
                ),
                "German": (
                    "Die Frage kann anhand der verfügbaren "
                    "Dokumentenauszüge nicht zuverlässig "
                    "beantwortet werden."
                ),
            }

            return {
                "question": question,
                "response_language": response_language,
                "answer": fallback_messages[response_language],
                "sources": [],
            }

        context = format_context(retrieved_chunks)

        user_prompt = build_user_prompt(
            question=question,
            context=context,
            response_language=response_language,
        )

        generated_answer = self.llm.generate(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=user_prompt,
        )

        sources = []

        for index, chunk in enumerate(retrieved_chunks, start=1):
            sources.append({
                "source_id": index,
                "chunk_id": chunk.get("chunk_id"),
                "document_id": chunk.get("document_id"),
                "section_number": chunk.get("section_number"),
                "section_title": chunk.get("section_title"),
                "section_path": chunk.get("section_path", []),
                "page_start": chunk.get("page_start"),
                "page_end": chunk.get("page_end"),
                "score": chunk.get("score"),
            })

        return {
            "question": question,
            "response_language": response_language,
            "answer": generated_answer,
            "sources": sources,
        }

    def close(self) -> None:
        """Close retrieval resources."""
        self.retrieval.close()
