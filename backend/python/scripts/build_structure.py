
import logging

from src.aub_rag.structure.pipeline import (
    run_structure_pipeline,
)


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    document_structure = run_structure_pipeline()

    print("\nStructure summary")
    print("-----------------")
    print(f"Document ID: {document_structure.document_id}")
    print(f"File name: {document_structure.file_name}")
    print(f"Zone: {document_structure.zone.value}")
    print(f"Start page: {document_structure.start_page}")
    print(f"End page: {document_structure.end_page}")
    print(f"Page count: {document_structure.page_count}")
    print(f"Root sections: {len(document_structure.sections)}")


if __name__ == "__main__":
    main()
