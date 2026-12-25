
import json
import os
from dataclasses import asdict, fields
from pathlib import Path
from typing import Sequence

from src.aub_rag.models.chunk import DocumentChunk


def validate_chunks(
    chunks: Sequence[DocumentChunk],
) -> None:
    """Validate chunks before saving or after loading."""

    if not chunks:
        raise ValueError("Cannot process an empty chunk collection.")

    chunk_ids: set[str] = set()

    for expected_index, chunk in enumerate(chunks):

        # Chunk identity
        if not isinstance(chunk.chunk_id, str) or not chunk.chunk_id.strip():
            raise ValueError(
                f"Chunk at index {expected_index} has an invalid chunk_id."
            )

        if chunk.chunk_id in chunk_ids:
            raise ValueError(
                f"Duplicate chunk ID: {chunk.chunk_id}"
            )

        chunk_ids.add(chunk.chunk_id)

        if chunk.chunk_index != expected_index:
            raise ValueError(
                f"Invalid chunk index for {chunk.chunk_id}. "
                f"Expected {expected_index}, "
                f"received {chunk.chunk_index}."
            )

        # Content
        if not isinstance(chunk.text, str) or not chunk.text.strip():
            raise ValueError(
                f"Chunk {chunk.chunk_id} contains invalid or empty text."
            )

        # Structural metadata
        if not isinstance(chunk.section_path, list) or not all(
            isinstance(item, str) for item in chunk.section_path
        ):
            raise ValueError(
                f"Invalid section_path in chunk {chunk.chunk_id}."
            )

        if not isinstance(chunk.content_types, list) or not all(
            isinstance(item, str) for item in chunk.content_types
        ):
            raise ValueError(
                f"Invalid content_types in chunk {chunk.chunk_id}."
            )

        # Page references
        for field_name in ("page_start", "page_end"):
            page_number = getattr(chunk, field_name)

            if page_number is not None and (
                not isinstance(page_number, int)
                or isinstance(page_number, bool)
                or page_number < 1
            ):
                raise ValueError(
                    f"Invalid {field_name} in chunk {chunk.chunk_id}."
                )

        if (
            chunk.page_start is not None
            and chunk.page_end is not None
            and chunk.page_start > chunk.page_end
        ):
            raise ValueError(
                f"Invalid page range in chunk {chunk.chunk_id}."
            )


def save_chunks(
    chunks: Sequence[DocumentChunk],
    output_path: Path,
) -> Path:
    """
    Save document chunks as JSON Lines.

    Each line represents one complete DocumentChunk.
    The output file is replaced only after successful writing.
    """

    validate_chunks(chunks)

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    temporary_path = output_path.with_name(
        output_path.name + ".tmp"
    )

    try:
        with temporary_path.open(
            "w",
            encoding="utf-8",
            newline="\n",
        ) as file:

            for chunk in chunks:
                json.dump(
                    asdict(chunk),
                    file,
                    ensure_ascii=False,
                )
                file.write("\n")

            file.flush()
            os.fsync(file.fileno())

        os.replace(temporary_path, output_path)

    finally:
        temporary_path.unlink(missing_ok=True)

    return output_path


def load_chunks(
    input_path: Path,
) -> list[DocumentChunk]:
    """
    Load and validate DocumentChunk objects from a JSONL artifact.
    """

    input_path = Path(input_path)

    if not input_path.is_file():
        raise FileNotFoundError(
            f"Chunk artifact not found: {input_path}"
        )

    chunks: list[DocumentChunk] = []

    # Expected fields from the current DocumentChunk model.
    expected_fields = {
        field.name
        for field in fields(DocumentChunk)
    }

    with input_path.open("r", encoding="utf-8") as file:

        for line_number, line in enumerate(file, start=1):

            if not line.strip():
                continue

            try:
                record = json.loads(line)

                if not isinstance(record, dict):
                    raise ValueError(
                        "Each JSONL record must be a JSON object."
                    )

                missing_fields = expected_fields - record.keys()
                unexpected_fields = record.keys() - expected_fields

                if missing_fields:
                    raise ValueError(
                        f"Missing fields: {sorted(missing_fields)}"
                    )

                if unexpected_fields:
                    raise ValueError(
                        f"Unexpected fields: {sorted(unexpected_fields)}"
                    )

                chunks.append(
                    DocumentChunk(**record)
                )

            except (json.JSONDecodeError, TypeError, ValueError) as error:
                raise ValueError(
                    f"Invalid chunk record at line {line_number} "
                    f"in {input_path}: {error}"
                ) from error

    validate_chunks(chunks)

    return chunks
