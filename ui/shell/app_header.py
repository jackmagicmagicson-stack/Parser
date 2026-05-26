"""Application header: branding, site tab, decorative art."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QSizePolicy, QWidget

from ui.shell.line_art_widget import LineArtWidget
from ui.shell.site_tab_bar import SiteTabBar
from ui.theme.tokens import SPACE_HEADER_MIN_HEIGHT, SPACE_SHELL, SPACE_WORKSPACE


class AppHeader(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("AppHeader")
        self.setMinimumHeight(int(SPACE_HEADER_MIN_HEIGHT))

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

        title_main = QLabel("Parser")
        title_main.setObjectName("AppTitle")
        title_dot = QLabel(".")
        title_dot.setObjectName("AppTitleAccent")
        title_row.addWidget(title_main, alignment=Qt.AlignmentFlag.AlignBottom)
        title_row.addWidget(title_dot, alignment=Qt.AlignmentFlag.AlignBottom)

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
        outer.addWidget(
            LineArtWidget(),
            stretch=2,
            alignment=Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop,
        )
