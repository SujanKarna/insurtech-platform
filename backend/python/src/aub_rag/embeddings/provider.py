
from abc import ABC, abstractmethod


class EmbeddingProvider(ABC):
    """Common interface for text embedding providers."""

    @abstractmethod
    def embed(self, texts: list[str]) -> list[list[float]]:
        """
        Generate embeddings for a list of texts.

        Returns:
            A list of embedding vectors.
        """
        raise NotImplementedError
