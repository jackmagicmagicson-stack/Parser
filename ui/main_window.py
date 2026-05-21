"""Main application window."""

from __future__ import annotations

from PySide6.QtGui import QAction
from PySide6.QtWidgets import QMainWindow, QStatusBar, QTabWidget

from db.category_db import CategoryDB
from ui.widgets.checko_tab import CheckoTab
from ui.widgets.kontur_tab import KonturTab


class MainWindow(QMainWindow):
    def __init__(self, category_db: CategoryDB, parent=None) -> None:
        super().__init__(parent)
        self._db = category_db
        self.setWindowTitle("Parser — Checko / Kontur Compass")
        self.resize(900, 600)

        self.tabs = QTabWidget()
        self.checko_tab = CheckoTab(category_db)
        self.kontur_tab = KonturTab(category_db)
        self.tabs.addTab(self.checko_tab, "Checko")
        self.tabs.addTab(self.kontur_tab, "Kontur Compass")
        self.setCentralWidget(self.tabs)

        self.setStatusBar(QStatusBar())
        self.statusBar().showMessage("Phase 0 — foundation")

        self._build_menu()

    def _build_menu(self) -> None:
        file_menu = self.menuBar().addMenu("Файл")
        exit_action = QAction("Выход", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
