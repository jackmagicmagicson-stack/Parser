"""Checko tab — placeholder controls for Phase 0."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from db.category_db import CategoryDB


class CheckoTab(QWidget):
    def __init__(self, category_db: CategoryDB, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._db = category_db
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        hint = QLabel(
            "Фильтры и парсинг будут доступны в Phase 1 (MVP).\n"
            "Сначала нажмите «Обновить категории» после реализации парсера."
        )
        hint.setWordWrap(True)
        layout.addWidget(hint)

        buttons = QGroupBox("Действия")
        btn_layout = QHBoxLayout(buttons)
        self.btn_refresh = QPushButton("Обновить категории")
        self.btn_run = QPushButton("Запустить задачу")
        self.btn_refresh.setEnabled(False)
        self.btn_run.setEnabled(False)
        self.btn_refresh.setToolTip("Будет активно в Phase 1")
        self.btn_run.setToolTip("Будет активно в Phase 1")
        btn_layout.addWidget(self.btn_refresh)
        btn_layout.addWidget(self.btn_run)
        layout.addWidget(buttons)

        self.status_label = QLabel("Готово (Phase 0 — каркас)")
        layout.addWidget(self.status_label)
        layout.addStretch()
