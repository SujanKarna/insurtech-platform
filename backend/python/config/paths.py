
from pathlib import Path
from typing import Any

import yaml


# --------------------------------------------------
# 1. Project roots
# --------------------------------------------------

PYTHON_BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPOSITORY_ROOT = PYTHON_BACKEND_ROOT.parents[1]

CONFIG_DIR = PYTHON_BACKEND_ROOT / "config"
PATHS_CONFIG_FILE = CONFIG_DIR / "paths.yaml"


# --------------------------------------------------
# 2. Configuration loading and validation
# --------------------------------------------------

def load_paths_config() -> dict[str, Any]:
    """Load and validate filesystem configuration."""

    if not PATHS_CONFIG_FILE.is_file():
        raise FileNotFoundError(
            f"Path configuration file not found: {PATHS_CONFIG_FILE}"
        )

    with PATHS_CONFIG_FILE.open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    if not isinstance(config, dict):
        raise ValueError(
            "paths.yaml must contain a non-empty YAML mapping."
        )

    for section in ("directories", "documents", "artifacts"):
        if section not in config:
            raise ValueError(
                f"Missing required section '{section}' in paths.yaml."
            )

        if not isinstance(config[section], dict):
            raise ValueError(
                f"Section '{section}' must be a YAML mapping."
            )

    return config


PATHS_CONFIG = load_paths_config()


# --------------------------------------------------
# 3. Path resolution
# --------------------------------------------------

def resolve_path(path: str | Path) -> Path:
    """
    Resolve a path relative to the repository root.

    Absolute paths are accepted only when they remain
    inside the repository root.
    """

    path = Path(path)
    resolved = (
        path if path.is_absolute() else REPOSITORY_ROOT / path
    ).resolve()

    if not resolved.is_relative_to(REPOSITORY_ROOT):
        raise ValueError(
            f"Configured path must remain inside the repository: {path}"
        )

    return resolved


def resolve_file_path(
    directory: str | Path,
    filename: str,
) -> Path:
    """Resolve and validate a complete file path."""

    if not filename:
        raise ValueError("Filename cannot be empty.")

    return resolve_path(Path(directory) / filename)


def get_directory(name: str) -> Path:
    """Get a configured directory."""

    try:
        relative_path = PATHS_CONFIG["directories"][name]
    except KeyError:
        raise KeyError(
            f"Directory '{name}' is not defined in paths.yaml."
        ) from None

    return resolve_path(relative_path)


def get_document_path(document_name: str) -> Path:
    """Get a configured source document path."""

    try:
        document = PATHS_CONFIG["documents"][document_name]

        return resolve_file_path(
            document["directory"],
            document["filename"],
        )

    except KeyError:
        raise KeyError(
            f"Document '{document_name}' is not correctly defined "
            "in paths.yaml."
        ) from None


def get_artifact_path(
    document_name: str,
    artifact_name: str,
) -> Path:
    """Get a configured generated artifact path."""

    try:
        artifact = PATHS_CONFIG["artifacts"][document_name][artifact_name]

        return resolve_file_path(
            artifact["directory"],
            artifact["filename"],
        )

    except KeyError:
        raise KeyError(
            f"Artifact '{artifact_name}' for document "
            f"'{document_name}' is not correctly defined "
            "in paths.yaml."
        ) from None


# --------------------------------------------------
# 4. Directory initialization
# --------------------------------------------------

def create_project_directories() -> None:
    """Create configured project directories."""

    directories: set[Path] = set()

    for relative_path in PATHS_CONFIG["directories"].values():
        directories.add(resolve_path(relative_path))

    for artifacts in PATHS_CONFIG["artifacts"].values():
        for artifact in artifacts.values():
            directories.add(resolve_path(artifact["directory"]))

    for directory in sorted(directories):
        directory.mkdir(parents=True, exist_ok=True)
