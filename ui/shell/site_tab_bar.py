"""Active site tab (Checko only)."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QPushButton, QWidget


class SiteTabBar(QWidget):
    site_changed = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("SiteTabBar")

        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)

        self._checko = QPushButton("Checko")
        self._checko.setObjectName("SiteTab")
        self._checko.setCheckable(True)
        self._checko.setChecked(True)
        self._checko.setEnabled(False)
        self._checko.setCursor(Qt.CursorShape.ArrowCursor)
        self._checko.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        row.addWidget(self._checko)
        self._active = "checko"

    def active_site(self) -> str:
        return self._active
