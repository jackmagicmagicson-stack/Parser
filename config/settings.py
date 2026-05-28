"""Application settings loaded from settings.json with defaults."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

DEFAULTS: dict[str, Any] = {
    "SLEEP_BETWEEN_REQUESTS": 2.0,
    "MAX_RESULTS_PER_PAGE": 50,
    "MAX_PAGES": 100,
    "OUTPUT_DIR": "output",
    "DB_PATH": "data/categories.db",
    "DEFAULT_LIMIT": 50,
    "DEFAULT_STATUS": "действующее",
    "DEFAULT_REVENUE_MIN": 0,
    "DEFAULT_REVENUE_MAX": 0,
    "REVENUE_UNIT": "mln",
    "LOG_LEVEL": "INFO",
    "LOG_FILE": "logs/app.log",
    "CHROME_HEADLESS": False,
    "MAX_REGIONS_PER_TASK": 20,
    "CARD_PARSER_WORKERS": 2,
    "CARD_PARSER_WORKERS_MAX": 4,
    "EXPORT_BITRIX_CSV_DEFAULT": False,
}

SITES: dict[str, str] = {
    "checko": "https://checko.ru/search/advanced",
}

CARD_PARSER_WORKERS_MIN = 1
CARD_PARSER_WORKERS_UI_MAX = 10

SETTINGS_PATH = Path("settings.json")


def load_settings(path: Path | None = None) -> dict[str, Any]:
    """Load settings from JSON file merged over DEFAULTS."""
    if path is None:
        path = SETTINGS_PATH
    settings = DEFAULTS.copy()
    if path.exists():
        with path.open(encoding="utf-8") as f:
            user = json.load(f)
        settings.update(user)
    return settings


def save_settings(settings: dict[str, Any], path: Path | None = None) -> None:
    """Persist known settings keys to JSON; preserve unknown keys from existing file."""
    if path is None:
        path = SETTINGS_PATH

    payload: dict[str, Any] = {}
    if path.exists():
        with path.open(encoding="utf-8") as f:
            payload = json.load(f)

    for key in DEFAULTS:
        payload[key] = settings[key]

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.write("\n")


def apply_settings_patch(patch: dict[str, Any]) -> dict[str, Any]:
    """Merge patch into global SETTINGS and return it."""
    SETTINGS.update(patch)
    return SETTINGS


def ensure_app_dirs(settings: dict[str, Any]) -> None:
    """Create output, logs, and database parent directories."""
    Path(settings["OUTPUT_DIR"]).mkdir(parents=True, exist_ok=True)
    Path(settings["LOG_FILE"]).parent.mkdir(parents=True, exist_ok=True)
    Path(settings["DB_PATH"]).parent.mkdir(parents=True, exist_ok=True)


SETTINGS = load_settings()
