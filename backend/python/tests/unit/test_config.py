
import pytest

from config.paths import (
    REPOSITORY_ROOT,
    PYTHON_BACKEND_ROOT,
    get_artifact_path,
    get_directory,
    get_document_path,
    resolve_file_path,
    resolve_path,
)
from config.settings import SETTINGS, get_setting


# --------------------------------------------------
# 1. Project root tests
# --------------------------------------------------

def test_project_roots_exist():
    assert REPOSITORY_ROOT.is_dir()
    assert PYTHON_BACKEND_ROOT.is_dir()
    assert PYTHON_BACKEND_ROOT.is_relative_to(REPOSITORY_ROOT)


# --------------------------------------------------
# 2. Directory configuration tests
# --------------------------------------------------

def test_configured_directories_resolve_inside_repository():
    for name in ("data", "raw", "interim", "processed", "chunks", "embeddings"):
        path = get_directory(name)

        assert path.is_absolute()
        assert path.is_relative_to(REPOSITORY_ROOT)


def test_unknown_directory_raises_error():
    with pytest.raises(KeyError):
        get_directory("unknown_directory")


# --------------------------------------------------
# 3. Document and artifact path tests
# --------------------------------------------------

def test_gdv_aub_document_path():
    path = get_document_path("gdv_aub")

    assert path.name == "gdv_aub.pdf"
    assert path.parent.is_relative_to(REPOSITORY_ROOT)


def test_gdv_aub_artifact_paths():
    chunks_path = get_artifact_path("gdv_aub", "chunks")
    embeddings_path = get_artifact_path("gdv_aub", "embeddings")

    assert chunks_path.name == "gdv_aub_chunks.jsonl"
    assert embeddings_path.name == "gdv_aub_embeddings.jsonl"

    assert chunks_path.parent.is_relative_to(REPOSITORY_ROOT)
    assert embeddings_path.parent.is_relative_to(REPOSITORY_ROOT)


def test_unknown_document_raises_error():
    with pytest.raises(KeyError):
        get_document_path("unknown_document")


def test_unknown_artifact_raises_error():
    with pytest.raises(KeyError):
        get_artifact_path("gdv_aub", "unknown_artifact")


# --------------------------------------------------
# 4. Path security tests
# --------------------------------------------------

def test_resolve_path_rejects_path_outside_repository():
    with pytest.raises(ValueError):
        resolve_path("../../outside")


def test_resolve_file_path_rejects_path_traversal():
    with pytest.raises(ValueError):
        resolve_file_path(
            "data/raw",
            "../../../../outside.pdf",
        )


# --------------------------------------------------
# 5. Settings configuration tests
# --------------------------------------------------

def test_required_settings_sections_exist():
    required_sections = {
        "app",
        "document",
        "download",
        "text_cleaning",
        "embedding",
        "vector_store",
    }

    assert required_sections.issubset(SETTINGS.keys())


def test_embedding_settings():
    assert get_setting("embedding", "model_name") == "BAAI/bge-m3"
    assert get_setting("embedding", "dimension") == 1024


def test_vector_store_settings():
    assert get_setting("vector_store", "provider") == "qdrant"
    assert get_setting("vector_store", "qdrant", "port") == 6333


def test_document_settings():
    assert get_setting("document", "gdv_aub", "language") == "de"

    source_url = get_setting(
        "document",
        "gdv_aub",
        "source_url",
    )

    assert source_url.startswith("https://")


def test_missing_setting_raises_error():
    with pytest.raises(KeyError):
        get_setting("unknown", "setting")
