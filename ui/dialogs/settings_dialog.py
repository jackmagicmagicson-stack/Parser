"""Application settings dialog."""

from __future__ import annotations

from typing import Any

from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QSpinBox,
    QVBoxLayout,
)

from config.settings import (
    CARD_PARSER_WORKERS_MIN,
    CARD_PARSER_WORKERS_UI_MAX,
)
from ui.presentation.filter_fields import configure_filter_spin


class SettingsDialog(QDialog):
    def __init__(self, settings: dict[str, Any], parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Параметры парсера")
        self.setMinimumWidth(420)

        self.workers_spin = QSpinBox()
        self.workers_spin.setRange(CARD_PARSER_WORKERS_MIN, CARD_PARSER_WORKERS_UI_MAX)
        configure_filter_spin(self.workers_spin)

        self.show_browser_checkbox = QCheckBox("Показывать окно браузера")

        hint = QLabel(
            "1 = последовательная загрузка карточек; "
            f"при N>1 откроется до {CARD_PARSER_WORKERS_UI_MAX} окон Chrome."
        )
        hint.setObjectName("FieldHint")
        hint.setWordWrap(True)

        form = QFormLayout()
        form.addRow("Параллельных браузеров", self.workers_spin)
        form.addRow("", self.show_browser_checkbox)
        form.addRow("", hint)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

        self.load_from_settings(settings)

    def load_from_settings(self, settings: dict[str, Any]) -> None:
        workers = int(settings.get("CARD_PARSER_WORKERS", 1))
        workers = max(CARD_PARSER_WORKERS_MIN, min(workers, CARD_PARSER_WORKERS_UI_MAX))
        self.workers_spin.setValue(workers)
        self.show_browser_checkbox.setChecked(not bool(settings.get("CHROME_HEADLESS", False)))

    def apply_to_settings(self, settings: dict[str, Any]) -> None:
        workers = self.workers_spin.value()
        settings["CARD_PARSER_WORKERS"] = workers
        settings["CARD_PARSER_WORKERS_MAX"] = workers
        settings["CHROME_HEADLESS"] = not self.show_browser_checkbox.isChecked()
