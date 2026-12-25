
from src.aub_rag.embeddings.ollama_provider import (
    OllamaEmbeddingProvider,
)
from src.aub_rag.vector_store.qdrant_store import QdrantStore

from config.settings import get_setting


class RetrievalPipeline:
    """Generate query embeddings and retrieve relevant chunks."""

    def __init__(self) -> None:
        # Embedding configuration
        self.embedding_model = get_setting(
            "embedding", "model_name"
        )
        self.embedding_dimension = get_setting(
            "embedding", "dimension"
        )
        embedding_base_url = get_setting(
            "embedding", "base_url"
        )
        embedding_keep_alive = get_setting(
            "embedding", "keep_alive"
        )
        embedding_timeout = get_setting(
            "embedding", "request_timeout_seconds"
        )

        # Qdrant configuration
        qdrant_host = get_setting(
            "vector_store", "qdrant", "host"
        )
        qdrant_port = get_setting(
            "vector_store", "qdrant", "port"
        )
        qdrant_collection = get_setting(
            "vector_store", "qdrant", "collection_name"
        )
        qdrant_distance = get_setting(
            "vector_store", "qdrant", "distance"
        )

        # Initialize embedding provider
        self.embedding_provider = OllamaEmbeddingProvider(
            base_url=embedding_base_url,
            model_name=self.embedding_model,
            dimension=self.embedding_dimension,
            keep_alive=embedding_keep_alive,
            timeout_seconds=embedding_timeout,
        )

        # Initialize vector store
        self.vector_store = QdrantStore(
            host=qdrant_host,
            port=qdrant_port,
            collection_name=qdrant_collection,
            vector_size=self.embedding_dimension,
            distance=qdrant_distance,
        )

    def search(
        self,
        question: str,
        top_k: int = 5,
        score_threshold: float | None = None,
    ) -> list[dict]:
        """Retrieve the most relevant chunks for a question."""

        if not isinstance(question, str) or not question.strip():
            raise ValueError("Question must not be empty.")

        if top_k <= 0:
            raise ValueError("top_k must be positive.")

        # Step 1: Generate query embedding
        query = question.strip()

        query_embeddings = self.embedding_provider.embed([query])

        if len(query_embeddings) != 1:
            raise RuntimeError(
                "Expected exactly one query embedding."
            )

        query_vector = query_embeddings[0]

        # Step 2: Search Qdrant
        results = self.vector_store.search(
            query_vector=query_vector,
            limit=top_k,
            score_threshold=score_threshold,
        )

        return results

    def close(self) -> None:
        """Release Qdrant connection."""
        self.vector_store.close()
