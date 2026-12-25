
import json
import math
from collections import Counter

from config.paths import get_artifact_path
from config.settings import get_setting
from src.aub_rag.embeddings.pipeline import load_chunks


def main() -> None:
    embedding_path = get_artifact_path("gdv_aub", "embeddings")
    chunk_path = get_artifact_path("gdv_aub", "chunks")

    expected_dimension = get_setting("embedding", "dimension")
    expected_model = get_setting("embedding", "model_name")

    chunks = load_chunks(chunk_path)

    embeddings = []

    with embedding_path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

            record = json.loads(line)

            vector = record.get("embedding")

            if not isinstance(vector, list):
                raise ValueError(f"Missing vector at line {line_number}.")

            if len(vector) != expected_dimension:
                raise ValueError(
                    f"Invalid dimension at line {line_number}: "
                    f"{len(vector)}"
                )

            if record.get("embedding_model") != expected_model:
                raise ValueError(
                    f"Unexpected model at line {line_number}."
                )

            if any(
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                for value in vector
            ):
                raise ValueError(
                    f"Invalid vector values at line {line_number}."
                )

            norm = math.sqrt(sum(value * value for value in vector))

            if norm == 0:
                raise ValueError(
                    f"Zero vector detected at line {line_number}."
                )

            embeddings.append(record)

    chunk_ids = [record["chunk_id"] for record in embeddings]

    if len(chunk_ids) != len(set(chunk_ids)):
        raise ValueError("Duplicate chunk IDs found.")

    if Counter(chunk_ids) != Counter(
        chunk["chunk_id"] for chunk in chunks
    ):
        raise ValueError(
            "Embedding records do not match the original chunks."
        )

    print("\n========== EMBEDDING VALIDATION ==========")
    print(f"Original chunks:       {len(chunks)}")
    print(f"Embedded chunks:       {len(embeddings)}")
    print(f"Vector dimension:      {expected_dimension}")
    print(f"Embedding model:       {expected_model}")
    print(f"Unique chunk IDs:      {len(set(chunk_ids))}")
    print(f"All vectors valid:     Yes")
    print(f"Chunk IDs match:       Yes")

    print("\n========== CONTENT DISTRIBUTION ==========")

    content_types = Counter(
        content_type
        for record in embeddings
        for content_type in record["content_types"]
    )

    for content_type, count in sorted(content_types.items()):
        print(f"{content_type}: {count}")

    print("\nEmbedding validation completed successfully.")


if __name__ == "__main__":
    main()
