
import hashlib
from io import BytesIO
from pathlib import Path
from urllib.error import URLError

import pytest

from src.aub_rag.ingestion import downloader
from src.aub_rag.models.provenance import DocumentProvenance


# --------------------------------------------------
# Test helpers
# --------------------------------------------------

VALID_PDF = b"%PDF-1.7\nMock PDF document content\n%%EOF"


class MockResponse:
    """Mock HTTP response supporting context-manager usage."""

    def __init__(self, content: bytes):
        self.stream = BytesIO(content)

    def read(self, size: int = -1) -> bytes:
        return self.stream.read(size)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.stream.close()


def configure_download_settings(monkeypatch):
    """Provide deterministic download settings for tests."""

    settings = {
        "timeout_seconds": 10,
        "chunk_size_bytes": 8,
    }

    monkeypatch.setattr(
        downloader,
        "get_setting",
        lambda *keys: settings[keys[-1]],
    )


# --------------------------------------------------
# Successful download
# --------------------------------------------------

def test_download_document_success(tmp_path, monkeypatch):
    configure_download_settings(monkeypatch)

    destination = tmp_path / "gdv_aub.pdf"
    provenance_path = tmp_path / "gdv_aub.provenance.json"

    monkeypatch.setattr(
        downloader,
        "urlopen",
        lambda request, timeout: MockResponse(VALID_PDF),
    )

    provenance = downloader.download_document(
        url="https://example.com/gdv_aub.pdf",
        destination=destination,
        provenance_path=provenance_path,
    )

    assert destination.exists()
    assert destination.read_bytes() == VALID_PDF

    assert provenance_path.exists()
    assert isinstance(provenance, DocumentProvenance)

    assert provenance.source_url == "https://example.com/gdv_aub.pdf"
    assert provenance.file_name == "gdv_aub.pdf"
    assert provenance.file_path == destination
    assert provenance.file_size == len(VALID_PDF)
    assert provenance.sha256 == hashlib.sha256(VALID_PDF).hexdigest()
    assert provenance.downloaded_at.tzinfo is not None


# --------------------------------------------------
# File integrity
# --------------------------------------------------

def test_download_document_calculates_correct_hash(
    tmp_path,
    monkeypatch,
):
    configure_download_settings(monkeypatch)

    destination = tmp_path / "document.pdf"
    provenance_path = tmp_path / "document.provenance.json"

    monkeypatch.setattr(
        downloader,
        "urlopen",
        lambda request, timeout: MockResponse(VALID_PDF),
    )

    provenance = downloader.download_document(
        url="https://example.com/document.pdf",
        destination=destination,
        provenance_path=provenance_path,
    )

    expected_hash = hashlib.sha256(VALID_PDF).hexdigest()

    assert provenance.sha256 == expected_hash


def test_download_document_records_correct_file_size(
    tmp_path,
    monkeypatch,
):
    configure_download_settings(monkeypatch)

    destination = tmp_path / "document.pdf"
    provenance_path = tmp_path / "document.provenance.json"

    monkeypatch.setattr(
        downloader,
        "urlopen",
        lambda request, timeout: MockResponse(VALID_PDF),
    )

    provenance = downloader.download_document(
        url="https://example.com/document.pdf",
        destination=destination,
        provenance_path=provenance_path,
    )

    assert provenance.file_size == destination.stat().st_size


# --------------------------------------------------
# PDF validation
# --------------------------------------------------

def test_download_document_rejects_invalid_pdf(
    tmp_path,
    monkeypatch,
):
    configure_download_settings(monkeypatch)

    destination = tmp_path / "document.pdf"
    provenance_path = tmp_path / "document.provenance.json"

    monkeypatch.setattr(
        downloader,
        "urlopen",
        lambda request, timeout: MockResponse(b"This is not a PDF"),
    )

    with pytest.raises(ValueError, match="not a valid PDF"):
        downloader.download_document(
            url="https://example.com/document.pdf",
            destination=destination,
            provenance_path=provenance_path,
        )

    assert not destination.exists()
    assert not provenance_path.exists()


# --------------------------------------------------
# HTTP failures
# --------------------------------------------------

def test_download_document_handles_http_failure(
    tmp_path,
    monkeypatch,
):
    configure_download_settings(monkeypatch)

    destination = tmp_path / "document.pdf"
    provenance_path = tmp_path / "document.provenance.json"

    def mock_urlopen(request, timeout):
        raise URLError("Connection failed")

    monkeypatch.setattr(downloader, "urlopen", mock_urlopen)

    with pytest.raises(URLError):
        downloader.download_document(
            url="https://example.com/document.pdf",
            destination=destination,
            provenance_path=provenance_path,
        )

    assert not destination.exists()
    assert not provenance_path.exists()


# --------------------------------------------------
# Existing destination preservation
# --------------------------------------------------

def test_download_document_preserves_existing_file_on_failure(
    tmp_path,
    monkeypatch,
):
    configure_download_settings(monkeypatch)

    destination = tmp_path / "document.pdf"
    provenance_path = tmp_path / "document.provenance.json"

    original_content = b"%PDF-1.4\nOriginal document"

    destination.write_bytes(original_content)

    def mock_urlopen(request, timeout):
        return MockResponse(b"Invalid response")

    monkeypatch.setattr(downloader, "urlopen", mock_urlopen)

    with pytest.raises(ValueError, match="not a valid PDF"):
        downloader.download_document(
            url="https://example.com/document.pdf",
            destination=destination,
            provenance_path=provenance_path,
        )

    assert destination.read_bytes() == original_content


# --------------------------------------------------
# Temporary file cleanup
# --------------------------------------------------

def test_download_document_cleans_temporary_file_on_failure(
    tmp_path,
    monkeypatch,
):
    configure_download_settings(monkeypatch)

    destination = tmp_path / "document.pdf"
    provenance_path = tmp_path / "document.provenance.json"

    monkeypatch.setattr(
        downloader,
        "urlopen",
        lambda request, timeout: MockResponse(b"Invalid response"),
    )

    with pytest.raises(ValueError):
        downloader.download_document(
            url="https://example.com/document.pdf",
            destination=destination,
            provenance_path=provenance_path,
        )

    temporary_files = list(tmp_path.glob("*.part"))
    hidden_temporary_files = list(tmp_path.glob(".*.part"))

    assert temporary_files == []
    assert hidden_temporary_files == []


# --------------------------------------------------
# Configuration validation
# --------------------------------------------------

@pytest.mark.parametrize(
    ("timeout", "chunk_size"),
    [
        (0, 8192),
        (-1, 8192),
        (60, 0),
        (60, -1),
    ],
)
def test_download_document_rejects_invalid_settings(
    tmp_path,
    monkeypatch,
    timeout,
    chunk_size,
):
    settings = {
        "timeout_seconds": timeout,
        "chunk_size_bytes": chunk_size,
    }

    monkeypatch.setattr(
        downloader,
        "get_setting",
        lambda *keys: settings[keys[-1]],
    )

    with pytest.raises(ValueError, match="must be positive"):
        downloader.download_document(
            url="https://example.com/document.pdf",
            destination=tmp_path / "document.pdf",
            provenance_path=tmp_path / "document.provenance.json",
        )
