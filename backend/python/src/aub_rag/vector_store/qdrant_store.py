
import uuid
from typing import Any
import math
from qdrant_client import QdrantClient, models


class QdrantStore:
    """Handles collection validation and point storage in Qdrant."""

    def __init__(
        self,
        host: str,
        port: int,
        collection_name: str,
        vector_size: int,
        distance: str,
    ) -> None:
        if vector_size <= 0:
            raise ValueError("Vector size must be positive.")

        self.collection_name = collection_name
        self.vector_size = vector_size

        try:
            self.distance = getattr(
                models.Distance, distance.upper()
            )
        except AttributeError:
            raise ValueError(
                f"Unsupported Qdrant distance metric: {distance}"
            ) from None

        self.client = QdrantClient(host=host, port=port)

    def close(self) -> None:
        self.client.close()

    @staticmethod
    def create_point_id(chunk_id: str) -> str:
        """Generate a stable UUID from a document chunk ID."""
        return str(
            uuid.uuid5(
                uuid.NAMESPACE_URL,
                f"insurtech-platform:{chunk_id}",
            )
        )

    def validate_collection(self) -> None:
        """Check that the configured collection exists and matches."""

        if not self.client.collection_exists(self.collection_name):
            raise RuntimeError(
                f"Qdrant collection '{self.collection_name}' "
                "does not exist. Create it before ingestion."
            )

        info = self.client.get_collection(self.collection_name)
        vectors = info.config.params.vectors

        # This project currently uses one unnamed dense vector per point.
        if isinstance(vectors, dict):
            raise ValueError(
                "The collection uses named vectors, but this project "
                "expects a single unnamed vector."
            )

        if vectors.size != self.vector_size:
            raise ValueError(
                f"Collection dimension mismatch: "
                f"expected {self.vector_size}, found {vectors.size}."
            )

        if vectors.distance != self.distance:
            raise ValueError(
                f"Collection distance mismatch: "
                f"expected {self.distance}, found {vectors.distance}."
            )

        print(f"Qdrant collection '{self.collection_name}' validated.")
        print(f"Vector dimension: {vectors.size}")
        print(f"Distance metric: {vectors.distance.value}")

    def upsert(
        self,
        records: list[dict[str, Any]],
        batch_size: int = 16,
    ) -> int:
        """Insert or update embedding records in Qdrant."""

        if batch_size <= 0:
            raise ValueError("Batch size must be positive.")

        self.validate_collection()

        allowed_payload_fields = {
            "chunk_id",
            "chunk_index",
            "text",
            "document_id",
            "part_title",
            "section_number",
            "section_title",
            "section_path",
            "content_types",
            "page_start",
            "page_end",
            "embedding_model",
            "embedding_dimension",
        }

        seen_chunk_ids: set[str] = set()

        for record in records:
            chunk_id = record.get("chunk_id")
            vector = record.get("embedding")

            if not isinstance(chunk_id, str) or not chunk_id.strip():
                raise ValueError("Every record must have a valid chunk_id.")

            if chunk_id in seen_chunk_ids:
                raise ValueError(f"Duplicate chunk ID: {chunk_id}")

            seen_chunk_ids.add(chunk_id)

            if not isinstance(vector, list):
                raise ValueError(
                    f"Embedding for {chunk_id} must be a list."
                )

            if len(vector) != self.vector_size:
                raise ValueError(
                    f"Invalid vector dimension for {chunk_id}: "
                    f"expected {self.vector_size}, got {len(vector)}."
                )

            for value in vector:
                if (
                    isinstance(value, bool)
                    or not isinstance(value, (int, float))
                    or not math.isfinite(value)
                ):
                    raise ValueError(
                        f"Invalid numeric value in embedding {chunk_id}."
                    )

        total = len(records)

        for start in range(0, total, batch_size):
            batch = records[start:start + batch_size]
            points = []

            for record in batch:
                payload = {
                    key: value
                    for key, value in record.items()
                    if key in allowed_payload_fields
                    and value is not None
                }

                points.append(
                    models.PointStruct(
                        id=self.create_point_id(record["chunk_id"]),
                        vector=record["embedding"],
                        payload=payload,
                    )
                )

            self.client.upsert(
                collection_name=self.collection_name,
                points=points,
                wait=True,
            )

            print(
                f"Uploaded {min(start + len(batch), total)}"
                f"/{total} points."
            )

        return total

    def count_points(self) -> int:
        result = self.client.count(
            collection_name=self.collection_name,
            exact=True,
        )
        return result.count


    def search(
        self,
        query_vector: list[float],
        limit: int = 5,
        score_threshold: float | None = None,
    ) -> list[dict]:
        """Search Qdrant for the most similar document chunks."""

        if not isinstance(query_vector, list):
            raise TypeError("Query vector must be a list.")

        if len(query_vector) != self.vector_size:
            raise ValueError(
                f"Query vector dimension mismatch: "
                f"expected {self.vector_size}, "
                f"got {len(query_vector)}."
            )

        if limit <= 0:
            raise ValueError("Search limit must be positive.")

        if score_threshold is not None and not (
            -1.0 <= score_threshold <= 1.0
        ):
            raise ValueError(
                "Cosine similarity threshold must be between -1 and 1."
            )

        for value in query_vector:
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
            ):
                raise ValueError("Query vector contains invalid values.")

        self.validate_collection()

        response = self.client.query_points(
            collection_name=self.collection_name,
            query=query_vector,
            limit=limit,
            score_threshold=score_threshold,
            with_payload=True,
            with_vectors=False,
        )

        results = []

        for point in response.points:
            payload = point.payload or {}

            results.append({
                "chunk_id": payload.get("chunk_id"),
                "document_id": payload.get("document_id"),
                "text": payload.get("text"),
                "part_title": payload.get("part_title"),
                "section_number": payload.get("section_number"),
                "section_title": payload.get("section_title"),
                "section_path": payload.get("section_path", []),
                "content_types": payload.get("content_types", []),
                "page_start": payload.get("page_start"),
                "page_end": payload.get("page_end"),
                "embedding_model": payload.get("embedding_model"),
                "score": point.score,
            })

        return results
