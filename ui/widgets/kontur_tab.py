"""Kontur Compass tab — stub until Phase 2."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from db.category_db import CategoryDB


class KonturTab(QWidget):
    def __init__(self, category_db: CategoryDB, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._db = category_db
        layout = QVBoxLayout(self)
        label = QLabel("Доступно в Phase 2")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(label)
        layout.addStretch()
