"""Application header: branding, site tab, decorative art."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QHBoxLayout, QLabel, QSizePolicy, QWidget

from ui.shell.line_art_widget import LineArtWidget
from ui.shell.site_tab_bar import SiteTabBar
from ui.theme.title_scale import (
    header_min_height,
    line_art_height,
    line_art_min_width,
    title_pixel_size,
)
from ui.theme.tokens import ACCENT, SPACE_SHELL, SPACE_WORKSPACE, TEXT_PRIMARY

_TITLE_FAMILIES = [
    "SF Pro Display",
    "Helvetica Neue",
    "Segoe UI",
    "Arial",
    "sans-serif",
]


class AppHeader(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("AppHeader")

        outer = QHBoxLayout(self)
        pad = int(SPACE_SHELL)
        outer.setContentsMargins(pad, pad, pad, int(SPACE_WORKSPACE) // 2)
        outer.setSpacing(32)
        outer.setAlignment(Qt.AlignmentFlag.AlignTop)

        title_host = QWidget()
        title_host.setSizePolicy(
            QSizePolicy.Policy.Minimum,
            QSizePolicy.Policy.Minimum,
        )
        title_row = QHBoxLayout(title_host)
        title_row.setContentsMargins(0, 0, 0, 0)
        title_row.setSpacing(0)
        title_row.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)

        self._title_main = QLabel("Parser")
        self._title_main.setObjectName("AppTitle")
        self._title_dot = QLabel(".")
        self._title_dot.setObjectName("AppTitleAccent")
        title_row.addWidget(self._title_main, alignment=Qt.AlignmentFlag.AlignBottom)
        title_row.addWidget(self._title_dot, alignment=Qt.AlignmentFlag.AlignBottom)

        tabs_host = QWidget()
        tabs_layout = QHBoxLayout(tabs_host)
        tabs_layout.setContentsMargins(0, 0, 0, 0)
        self.site_tabs = SiteTabBar()
        tabs_layout.addWidget(self.site_tabs)

        outer.addWidget(
            title_host,
            stretch=0,
            alignment=Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop,
        )
        outer.addWidget(
            tabs_host,
            stretch=1,
            alignment=Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignBottom,
        )
        self._line_art = LineArtWidget()
        outer.addWidget(
            self._line_art,
            stretch=2,
            alignment=Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop,
        )

        self._apply_title_scale()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._apply_title_scale()

    def _apply_title_scale(self) -> None:
        window = self.window()
        width = window.width() if window else self.width()
        px = title_pixel_size(width)
        self.setMinimumHeight(header_min_height(px))

        title_font = QFont()
        title_font.setFamilies(_TITLE_FAMILIES)
        title_font.setPixelSize(px)
        title_font.setWeight(QFont.Weight.Bold)
        title_font.setLetterSpacing(QFont.SpacingType.PercentageSpacing, 96)

        self._title_main.setFont(title_font)
        self._title_dot.setFont(title_font)
        self._title_main.setStyleSheet(f"color: {TEXT_PRIMARY}; background: transparent;")
        self._title_dot.setStyleSheet(f"color: {ACCENT}; background: transparent;")

        metrics = self._title_main.fontMetrics()
        line_h = metrics.height()
        self._title_main.setFixedHeight(line_h)
        self._title_dot.setFixedHeight(line_h)

        self._line_art.set_art_height(line_art_height(px))
        self._line_art.setMinimumWidth(line_art_min_width(px))
