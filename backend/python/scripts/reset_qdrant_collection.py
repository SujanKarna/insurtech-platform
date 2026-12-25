
from qdrant_client import QdrantClient, models

from config.settings import get_setting


def main() -> None:
    host = get_setting("vector_store", "qdrant", "host")
    port = get_setting("vector_store", "qdrant", "port")
    collection_name = get_setting(
        "vector_store", "qdrant", "collection_name"
    )
    vector_size = get_setting(
        "embedding", "dimension"
    )
    distance_name = get_setting(
        "vector_store", "qdrant", "distance"
    )

    distance = getattr(models.Distance, distance_name.upper(), None)

    if distance is None:
        raise ValueError(f"Unsupported distance metric: {distance_name}")

    client = QdrantClient(host=host, port=port)

    try:
        if client.collection_exists(collection_name):
            print(f"Deleting existing collection: {collection_name}")
            client.delete_collection(collection_name)
            print("Old collection deleted successfully.")
        else:
            print(f"Collection '{collection_name}' does not exist.")

        print(f"\nCreating fresh collection: {collection_name}")

        client.create_collection(
            collection_name=collection_name,
            vectors_config=models.VectorParams(
                size=vector_size,
                distance=distance,
            ),
        )

        info = client.get_collection(collection_name)

        print("\n========== NEW COLLECTION ==========")
        print(f"Name: {collection_name}")
        print(f"Status: {info.status}")
        print(f"Vector configuration: {info.config.params.vectors}")
        print(f"Points: {info.points_count}")

        print("\nCollection reset completed successfully.")

    finally:
        client.close()


if __name__ == "__main__":
    main()
