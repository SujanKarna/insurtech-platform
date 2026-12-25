
import json
import logging
from pathlib import Path
from typing import Any

from src.aub_rag.embeddings.ollama_provider import OllamaEmbeddingProvider
from config.paths import get_artifact_path
from config.settings import get_setting


logger = logging.getLogger(__name__)


def load_chunks(path: Path) -> list[dict[str, Any]]:
    """Load chunks from a JSONL file."""

    if not path.is_file():
        raise FileNotFoundError(f"Chunk file not found: {path}")

    chunks: list[dict[str, Any]] = []

    with path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

            try:
                chunk = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Invalid JSON at line {line_number} in {path}."
                ) from exc

            if not isinstance(chunk, dict):
                raise ValueError(
                    f"Chunk at line {line_number} must be a JSON object."
                )

            if not chunk.get("chunk_id"):
                raise ValueError(
                    f"Missing chunk_id at line {line_number}."
                )

            if not isinstance(chunk.get("text"), str) or not chunk["text"].strip():
                raise ValueError(
                    f"Missing or empty text at line {line_number}."
                )

            chunks.append(chunk)

    if not chunks:
        raise ValueError(f"No chunks found in {path}.")

    chunk_ids = [chunk["chunk_id"] for chunk in chunks]

    if len(chunk_ids) != len(set(chunk_ids)):
        raise ValueError("Duplicate chunk IDs found in the input file.")

    return chunks


def create_embedding_provider() -> OllamaEmbeddingProvider:
    """Create the configured embedding provider."""

    provider_name = get_setting("embedding", "provider")

    if provider_name != "ollama":
        raise ValueError(
            f"Unsupported embedding provider: {provider_name}"
        )

    return OllamaEmbeddingProvider(
        base_url=get_setting("embedding", "base_url"),
        model_name=get_setting("embedding", "model_name"),
        dimension=get_setting("embedding", "dimension"),
        keep_alive=get_setting("embedding", "keep_alive"),
        timeout_seconds=get_setting(
            "embedding", "request_timeout_seconds"
        ),
    )


def run_embedding_pipeline() -> Path:
    """Generate and persist embeddings for all document chunks."""

    input_path = get_artifact_path("gdv_aub", "chunks")
    output_path = get_artifact_path("gdv_aub", "embeddings")

    batch_size = get_setting("embedding", "batch_size")
    dimension = get_setting("embedding", "dimension")
    model_name = get_setting("embedding", "model_name")

    if not isinstance(batch_size, int) or batch_size < 1:
        raise ValueError("Embedding batch_size must be a positive integer.")

    if not isinstance(dimension, int) or dimension < 1:
        raise ValueError("Embedding dimension must be a positive integer.")

    chunks = load_chunks(input_path)
    provider = create_embedding_provider()

    output_path.parent.mkdir(parents=True, exist_ok=True)

    temporary_path = output_path.with_name(output_path.name + ".tmp")

    logger.info("Loaded %d chunks from %s", len(chunks), input_path)
    logger.info("Embedding model: %s", model_name)
    logger.info("Embedding dimension: %d", dimension)
    logger.info("Batch size: %d", batch_size)

    processed_count = 0

    try:
        with temporary_path.open("w", encoding="utf-8") as output_file:

            for start in range(0, len(chunks), batch_size):
                batch = chunks[start:start + batch_size]
                texts = [chunk["text"] for chunk in batch]

                vectors = provider.embed(texts)

                if len(vectors) != len(batch):
                    raise ValueError(
                        "Embedding count does not match batch size."
                    )

                for chunk, vector in zip(batch, vectors):
                    if len(vector) != dimension:
                        raise ValueError(
                            f"Invalid vector dimension for "
                            f"{chunk['chunk_id']}."
                        )

                    embedded_chunk = {
                        **chunk,
                        "embedding_model": model_name,
                        "embedding_dimension": dimension,
                        "embedding": vector,
                    }

                    output_file.write(
                        json.dumps(
                            embedded_chunk,
                            ensure_ascii=False,
                            allow_nan=False,
                        )
                        + "\n"
                    )

                processed_count += len(batch)

                logger.info(
                    "Embedded %d / %d chunks",
                    processed_count,
                    len(chunks),
                )

        temporary_path.replace(output_path)

    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise

    logger.info("Embedding pipeline completed successfully.")
    logger.info("Saved %d embeddings to %s", processed_count, output_path)

    return output_path
