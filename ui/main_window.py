"""Main application window."""

from __future__ import annotations

from PySide6.QtGui import QAction
from PySide6.QtWidgets import QMainWindow, QStatusBar

from db.category_db import CategoryDB
from ui.widgets.checko_tab import CheckoTab


class MainWindow(QMainWindow):
    def __init__(self, category_db: CategoryDB, parent=None) -> None:
        super().__init__(parent)
        self._db = category_db
        self.setWindowTitle("Parser — Checko")
        self.resize(1100, 720)

        self.checko_tab = CheckoTab(category_db)
        self.setCentralWidget(self.checko_tab)

        self.setStatusBar(QStatusBar())
        self.statusBar().showMessage("Готово")

        self._build_menu()

    def _build_menu(self) -> None:
        file_menu = self.menuBar().addMenu("Файл")
        exit_action = QAction("Выход", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
