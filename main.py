"""Parser desktop application entry point."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from config.settings import SETTINGS, ensure_app_dirs
from db.category_db import CategoryDB
from ui.main_window import MainWindow
from ui.theme.loader import apply_app_theme


def setup_logging() -> None:
    log_level = getattr(logging, str(SETTINGS.get("LOG_LEVEL", "INFO")).upper(), logging.INFO)
    log_file = Path(SETTINGS["LOG_FILE"])
    log_file.parent.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=log_level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )


def main() -> int:
    ensure_app_dirs(SETTINGS)
    setup_logging()

    db = CategoryDB(SETTINGS["DB_PATH"])
    db.init_schema()

    app = QApplication(sys.argv)
    apply_app_theme(app)
    window = MainWindow(db)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
