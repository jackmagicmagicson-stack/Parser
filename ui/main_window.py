"""Main application window."""

from __future__ import annotations

from PySide6.QtGui import QAction
from PySide6.QtWidgets import QMainWindow

from db.category_db import CategoryDB
from ui.shell.app_shell import AppShell
from ui.shell.app_status_bar import AppStatusBar


class MainWindow(QMainWindow):
    def __init__(self, category_db: CategoryDB, parent=None) -> None:
        super().__init__(parent)
        self._db = category_db
        self.setWindowTitle("Parser")
        self.resize(1280, 800)

        self.shell = AppShell(category_db)
        self.setCentralWidget(self.shell)

        self._status = AppStatusBar()
        self.setStatusBar(self._status)

        self._tab_busy = False
        self._wire_tab_signals()
        self._build_menu()
        self._status.set_db_count(category_db.count_cache_rows("checko"))
        self._status.set_ready("Готов к работе")

    def _wire_tab_signals(self) -> None:
        tab = self.shell.checko_tab
        tab.status_message_changed.connect(self._on_status_message)
        tab.busy_changed.connect(self._on_busy_changed)
        tab.cache_count_changed.connect(self._status.set_db_count)

    def _on_status_message(self, message: str) -> None:
        if message.startswith("Ошибка"):
            self._status.set_error(message)
        elif self._tab_busy:
            self._status.set_busy(message)
        else:
            self._status.set_ready(message)

    def _on_busy_changed(self, busy: bool) -> None:
        self._tab_busy = busy
        if not busy:
            self._status.set_db_count(self._db.count_cache_rows("checko"))

    def _build_menu(self) -> None:
        file_menu = self.menuBar().addMenu("Файл")
        exit_action = QAction("Выход", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
