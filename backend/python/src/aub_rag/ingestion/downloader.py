
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import Request, urlopen

from config.paths import get_document_path, get_artifact_path
from config.settings import get_setting
from src.aub_rag.models.provenance import DocumentProvenance


def download_document(
    url: str,
    destination: Path,
    provenance_path: Path,
) -> DocumentProvenance:
    """
    Download a document and generate its provenance metadata.

    The download is written to a temporary file first.
    The final destination is replaced only after successful
    download and basic PDF validation.

    Args:
        url: Source URL of the document.
        destination: Path where the downloaded document is stored.
        provenance_path: Path where provenance metadata is stored.

    Returns:
        DocumentProvenance containing the downloaded file metadata.

    Raises:
        ValueError: If download settings are invalid or the
                    downloaded content is not a PDF.
        URLError: If the download request fails.
    """

    destination = Path(destination)
    provenance_path = Path(provenance_path)

    destination.parent.mkdir(parents=True, exist_ok=True)

    timeout = get_setting("download", "timeout_seconds")
    chunk_size = get_setting("download", "chunk_size_bytes")

    if timeout <= 0 or chunk_size <= 0:
        raise ValueError(
            "Download timeout and chunk size must be positive."
        )

    request = Request(
        url,
        headers={
            "User-Agent": "InsurtechPlatform/1.0",
        },
    )

    file_hash = sha256()
    file_size = 0

    temporary_path: Path | None = None

    try:
        # Download into a temporary file in the destination directory.
        with NamedTemporaryFile(
            mode="wb",
            dir=destination.parent,
            prefix=f".{destination.name}.",
            suffix=".part",
            delete=False,
        ) as temporary_file:

            temporary_path = Path(temporary_file.name)

            with urlopen(request, timeout=timeout) as response:
                while chunk := response.read(chunk_size):
                    temporary_file.write(chunk)
                    file_hash.update(chunk)
                    file_size += len(chunk)

        # Validate the downloaded PDF signature.
        with temporary_path.open("rb") as file:
            if file.read(5) != b"%PDF-":
                raise ValueError(
                    f"Downloaded content is not a valid PDF: {url}"
                )

        # Create provenance metadata.
        provenance = DocumentProvenance(
            source_url=url,
            file_path=destination,
            file_name=destination.name,
            file_size=file_size,
            sha256=file_hash.hexdigest(),
            downloaded_at=datetime.now(timezone.utc),
        )

        # Replace the destination only after successful download
        # and validation.
        temporary_path.replace(destination)
        temporary_path = None

        # Save provenance metadata.
        provenance.save(provenance_path)

        return provenance

    finally:
        # Remove incomplete temporary files after failures.
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def download_gdv_aub() -> DocumentProvenance:
    """Download the configured GDV AUB 2020 document."""

    return download_document(
        url=get_setting("document", "gdv_aub", "source_url"),
        destination=get_document_path("gdv_aub"),
        provenance_path=get_artifact_path("gdv_aub", "provenance"),
    )
