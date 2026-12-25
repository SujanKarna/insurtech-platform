
import json
from pathlib import Path
from typing import Any

from config.paths import get_artifact_path
from config.settings import get_setting

from src.aub_rag.vector_store.qdrant_store import QdrantStore


def load_embedding_records(path: Path) -> list[dict[str, Any]]:
    """Load embedding records from a JSONL file."""

    if not path.is_file():
        raise FileNotFoundError(
            f"Embedding file not found: {path}"
        )

    records = []

    with path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Invalid JSON on line {line_number}: {exc}"
                ) from exc

            if not isinstance(record, dict):
                raise ValueError(
                    f"Line {line_number} must contain a JSON object."
                )

            records.append(record)

    if not records:
        raise ValueError("The embedding file contains no records.")

    return records


def run_qdrant_ingestion() -> None:
    """Load, validate, and upload embeddings to Qdrant."""

    embedding_path = get_artifact_path(
        "gdv_aub", "embeddings"
    )

    host = get_setting("vector_store", "qdrant", "host")
    port = get_setting("vector_store", "qdrant", "port")
    collection_name = get_setting(
        "vector_store", "qdrant", "collection_name"
    )
    distance = get_setting(
        "vector_store", "qdrant", "distance"
    )

    embedding_model = get_setting(
        "embedding", "model_name"
    )
    embedding_dimension = get_setting(
        "embedding", "dimension"
    )
    batch_size = get_setting(
        "embedding", "batch_size"
    )

    print("Loading embedding records...")
    records = load_embedding_records(embedding_path)

    print(f"Loaded {len(records)} embedding records.")

    # Validate model and dimension metadata.
    for index, record in enumerate(records, start=1):
        if record.get("embedding_model") != embedding_model:
            raise ValueError(
                f"Embedding model mismatch in record {index}."
            )

        if record.get("embedding_dimension") != embedding_dimension:
            raise ValueError(
                f"Embedding dimension metadata mismatch in record {index}."
            )

    store = QdrantStore(
        host=host,
        port=port,
        collection_name=collection_name,
        vector_size=embedding_dimension,
        distance=distance,
    )

    try:
        print("\nStarting Qdrant ingestion...")

        uploaded = store.upsert(
            records=records,
            batch_size=batch_size,
        )

        actual_count = store.count_points()

        print("\n========== INGESTION RESULTS ==========")
        print(f"Embedding records: {len(records)}")
        print(f"Records processed: {uploaded}")
        print(f"Points in collection: {actual_count}")

        if actual_count != len(records):
            raise RuntimeError(
                f"Point count mismatch: expected {len(records)}, "
                f"found {actual_count}."
            )

        print("\nQdrant ingestion completed successfully.")

    finally:
        store.close()
