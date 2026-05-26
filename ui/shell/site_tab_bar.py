"""Checko / Rusprofile site switcher (custom tabs)."""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QPushButton, QWidget

from ui.resources import load_icon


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
        self._checko.setCursor(Qt.CursorShape.PointingHandCursor)
        self._checko.clicked.connect(lambda: self._select("checko"))

        self._rusprofile = QPushButton("  Rusprofile")
        self._rusprofile.setObjectName("SiteTab")
        self._rusprofile.setCheckable(True)
        self._rusprofile.setEnabled(False)
        self._rusprofile.setToolTip("Rusprofile — в разработке")
        lock = load_icon("lock.svg", size=12)
        if not lock.isNull():
            self._rusprofile.setIcon(lock)
            self._rusprofile.setIconSize(QSize(12, 12))

        row.addWidget(self._checko)
        row.addWidget(self._rusprofile)
        row.addStretch(1)

        self._active = "checko"

    def _select(self, site: str) -> None:
        if site == "rusprofile":
            return
        self._active = site
        self._checko.setChecked(site == "checko")
        self._rusprofile.setChecked(False)
        self.site_changed.emit(site)

    def active_site(self) -> str:
        return self._active
