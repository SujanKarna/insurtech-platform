
import json
import math
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from src.aub_rag.embeddings.provider import EmbeddingProvider


class OllamaEmbeddingProvider(EmbeddingProvider):
    """Generate embeddings using a locally running Ollama model."""

    def __init__(
        self,
        base_url: str,
        model_name: str,
        dimension: int,
        keep_alive: str = "10m",
        timeout_seconds: int = 120,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model_name = model_name
        self.dimension = dimension
        self.keep_alive = keep_alive
        self.timeout_seconds = timeout_seconds

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for the supplied texts."""

        if not texts:
            return []

        if any(not isinstance(text, str) or not text.strip() for text in texts):
            raise ValueError("All input texts must be non-empty strings.")

        url = f"{self.base_url}/api/embed"

        payload = {
            "model": self.model_name,
            "input": texts,
            "keep_alive": self.keep_alive,
        }

        request = Request(
            url=url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urlopen(
                request,
                timeout=self.timeout_seconds,
            ) as response:
                result = json.loads(response.read().decode("utf-8"))

        except HTTPError as exc:
            error_body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(
                f"Ollama returned HTTP {exc.code}: {error_body}"
            ) from exc

        except URLError as exc:
            raise ConnectionError(
                f"Could not connect to Ollama at {self.base_url}. "
                "Check whether Ollama is running."
            ) from exc

        except TimeoutError as exc:
            raise TimeoutError(
                "Ollama embedding request timed out."
            ) from exc

        embeddings = result.get("embeddings")

        if not isinstance(embeddings, list):
            raise ValueError(
                "Invalid Ollama response: missing embeddings list."
            )

        if len(embeddings) != len(texts):
            raise ValueError(
                f"Expected {len(texts)} embeddings, "
                f"but received {len(embeddings)}."
            )

        validated_embeddings: list[list[float]] = []

        for index, vector in enumerate(embeddings):
            if not isinstance(vector, list):
                raise ValueError(
                    f"Embedding {index} is not a vector."
                )

            if len(vector) != self.dimension:
                raise ValueError(
                    f"Embedding {index} has {len(vector)} dimensions; "
                    f"expected {self.dimension}."
                )

            if any(
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                for value in vector
            ):
                raise ValueError(
                    f"Embedding {index} contains invalid numeric values."
                )

            validated_embeddings.append(
                [float(value) for value in vector]
            )

        return validated_embeddings
