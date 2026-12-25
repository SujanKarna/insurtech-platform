
from qdrant_client import QdrantClient

from config.settings import get_setting


def main() -> None:
    host = get_setting("vector_store", "qdrant", "host")
    port = get_setting("vector_store", "qdrant", "port")
    collection_name = get_setting(
        "vector_store", "qdrant", "collection_name"
    )
    expected_dimension = get_setting(
        "embedding", "dimension"
    )

    client = QdrantClient(host=host, port=port)

    try:
        # --------------------------------------------------
        # Collection information
        # --------------------------------------------------

        if not client.collection_exists(collection_name):
            raise RuntimeError(
                f"Collection '{collection_name}' does not exist."
            )

        info = client.get_collection(collection_name)

        print("\n========== COLLECTION INFORMATION ==========")
        print(f"Name: {collection_name}")
        print(f"Status: {info.status}")
        print(f"Points count: {info.points_count}")
        print(f"Indexed vectors: {info.indexed_vectors_count}")

        # --------------------------------------------------
        # Retrieve sample points
        # --------------------------------------------------

        points, next_offset = client.scroll(
            collection_name=collection_name,
            limit=3,
            with_payload=True,
            with_vectors=True,
        )

        print("\n========== SAMPLE STORED POINTS ==========")

        if not points:
            raise RuntimeError("No points found in collection.")

        for index, point in enumerate(points, start=1):
            vector = point.vector

            if not isinstance(vector, list):
                raise ValueError(
                    f"Point {point.id} does not contain a single dense vector."
                )

            payload = point.payload or {}

            print(f"\n--- POINT {index} ---")
            print(f"UUID: {point.id}")
            print(f"Chunk ID: {payload.get('chunk_id')}")
            print(f"Document ID: {payload.get('document_id')}")
            print(f"Section: {payload.get('section_number')}")
            print(f"Section title: {payload.get('section_title')}")
            print(f"Pages: {payload.get('page_start')} - "
                  f"{payload.get('page_end')}")
            print(f"Content types: {payload.get('content_types')}")
            print(f"Vector dimension: {len(vector)}")
            print(f"Vector sample: {vector[:5]}")
            print(f"Text preview: {payload.get('text', '')[:300]}")

            if len(vector) != expected_dimension:
                raise ValueError(
                    f"Point {point.id} has dimension {len(vector)}, "
                    f"expected {expected_dimension}."
                )

            if not payload.get("chunk_id"):
                raise ValueError(
                    f"Point {point.id} is missing chunk_id."
                )

            if not payload.get("text"):
                raise ValueError(
                    f"Point {point.id} is missing text."
                )

        # --------------------------------------------------
        # Final validation
        # --------------------------------------------------

        print("\n========== VALIDATION ==========")

        expected_count = 94
        actual_count = info.points_count

        print(f"Expected points: {expected_count}")
        print(f"Actual points: {actual_count}")

        if actual_count != expected_count:
            raise ValueError(
                "Unexpected number of points in Qdrant."
            )

        print("Sample payloads: valid")
        print("Sample vectors: valid")
        print(f"Vector dimension: {expected_dimension}")
        print("\nQdrant inspection completed successfully.")

    finally:
        client.close()


if __name__ == "__main__":
    main()
