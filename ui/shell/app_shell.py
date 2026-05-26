"""Root shell: header + site workspace."""

from __future__ import annotations

from PySide6.QtWidgets import QVBoxLayout, QWidget

from db.category_db import CategoryDB
from ui.shell.app_header import AppHeader
from ui.theme.tokens import SPACE_SHELL
from ui.widgets.checko_tab import CheckoTab


class AppShell(QWidget):
    def __init__(self, category_db: CategoryDB, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("AppShell")

        root = QVBoxLayout(self)
        pad = int(SPACE_SHELL)
        root.setContentsMargins(0, 0, 0, pad)
        root.setSpacing(0)

        self.header = AppHeader()
        self.checko_tab = CheckoTab(category_db)

        root.addWidget(self.header)
        root.addWidget(self.checko_tab, stretch=1)
