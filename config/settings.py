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
    "KONTUR_LOGIN_URL": "https://kontur.ru/compass",
    "KONTUR_APP_URL": "https://compass.kontur-f.ru",
    "KONTUR_APP_URL_HOST": "compass.kontur-f.ru",
    "KONTUR_LOGIN_TIMEOUT_SEC": 600,
    "LOG_LEVEL": "INFO",
    "LOG_FILE": "logs/app.log",
    "CHROME_HEADLESS": False,
}

SITES: dict[str, str] = {
    "checko": "https://checko.ru/search/advanced",
    "kontur": "https://kontur.ru/compass",
}


def load_settings(path: Path | None = None) -> dict[str, Any]:
    """Load settings from JSON file merged over DEFAULTS."""
    if path is None:
        path = Path("settings.json")
    settings = DEFAULTS.copy()
    if path.exists():
        with path.open(encoding="utf-8") as f:
            user = json.load(f)
        settings.update(user)
    return settings


def ensure_app_dirs(settings: dict[str, Any]) -> None:
    """Create output, logs, and database parent directories."""
    Path(settings["OUTPUT_DIR"]).mkdir(parents=True, exist_ok=True)
    Path(settings["LOG_FILE"]).parent.mkdir(parents=True, exist_ok=True)
    Path(settings["DB_PATH"]).parent.mkdir(parents=True, exist_ok=True)


SETTINGS = load_settings()
