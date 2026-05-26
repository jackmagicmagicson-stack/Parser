"""Application header: branding, site tabs, decorative art."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ui.shell.line_art_widget import LineArtWidget
from ui.shell.site_tab_bar import SiteTabBar
from ui.theme.tokens import SPACE_SHELL, SPACE_WORKSPACE


class AppHeader(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("AppHeader")

        outer = QHBoxLayout(self)
        pad = int(SPACE_SHELL)
        outer.setContentsMargins(pad, pad, pad, int(SPACE_WORKSPACE) // 2)
        outer.setSpacing(24)

        left = QVBoxLayout()
        left.setSpacing(4)

        title_row = QHBoxLayout()
        title_row.setSpacing(0)
        title_main = QLabel("Parser")
        title_main.setObjectName("AppTitle")
        title_dot = QLabel(".")
        title_dot.setObjectName("AppTitleAccent")
        title_row.addWidget(title_main)
        title_row.addWidget(title_dot)
        title_row.addStretch(1)
        left.addLayout(title_row)

        sub1 = QLabel("Парсинг компаний и организаций с Checko.ru")
        sub1.setObjectName("AppSubtitle")
        sub2 = QLabel("Быстрый и точный сбор данных для анализа и исследований.")
        sub2.setObjectName("AppSubtitle")
        left.addWidget(sub1)
        left.addWidget(sub2)

        center = QVBoxLayout()
        center.setSpacing(8)
        self.site_tabs = SiteTabBar()
        center.addWidget(self.site_tabs, alignment=Qt.AlignmentFlag.AlignLeft)
        center.addStretch(1)

        outer.addLayout(left, stretch=2)
        outer.addLayout(center, stretch=2)
        outer.addWidget(LineArtWidget(), stretch=3)
