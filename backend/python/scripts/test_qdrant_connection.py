
from qdrant_client import QdrantClient

from config.settings import get_setting


def main() -> None:
    host = get_setting("vector_store", "qdrant", "host")
    port = get_setting("vector_store", "qdrant", "port")

    url = f"http://{host}:{port}"

    print(f"Connecting to Qdrant at {url}...")

    client = QdrantClient(url=url)

    collections = client.get_collections()

    print("\nConnection successful!")
    print("Existing collections:")

    if not collections.collections:
        print("No collections created yet.")
    else:
        for collection in collections.collections:
            print(f"- {collection.name}")

    client.close()


if __name__ == "__main__":
    main()
