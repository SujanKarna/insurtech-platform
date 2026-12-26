from pathlib import Path
from typing import Any

import yaml

from config.paths import CONFIG_DIR

# --------------------------------------------------
# 1. Configuration file
# --------------------------------------------------

SETTINGS_CONFIG_FILE = CONFIG_DIR / "settings.yaml"

# --------------------------------------------------
# 2. Load and validate settings
# --------------------------------------------------

def load_settings() -> dict[str, Any]:
    """Load and validate the settings configuration."""
    if not SETTINGS_CONFIG_FILE.is_file():
        raise FileNotFoundError(
            f"Settings configuration file not found: {SETTINGS_CONFIG_FILE}"
        )
    with SETTINGS_CONFIG_FILE.open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    if not isinstance(config, dict):
        raise ValueError(
            "settings.yaml must contain a non-empty YAML mapping."
        )

    required_sections = (
        "app",
        "document",
        "download",
        "text_cleaning",
        "embedding",
        "vector_store",
        "llm",
        )

    for sections in required_sections:
        if sections not in config:
            raise ValueError(
                f"Missing required section '{sections}' in settings.yaml."
            )

        if not isinstance(config[sections], dict):
            raise ValueError(
                f"Section '{sections}' must be a YAML mapping."
            )

    if not isinstance(config["document"].get("gdv_aub"), dict):
        raise ValueError(
            "Missing or invalid 'document.gdv_aub' configuration."
        )

    return config

# Load settings once when the module is imported.
SETTINGS = load_settings()

# --------------------------------------------------
# 3. Retrieve nested settings
# --------------------------------------------------

def get_setting(*keys: str) -> Any:
    """Retrieve a nested setting from the loaded configuration."""
    value: Any = SETTINGS
    for key in keys:
        if not isinstance(value, dict) or key not in value:

            raise KeyError(f"Setting '{'.'.join(keys)}' not found in settings.yaml.")
        value = value[key]
    return value

