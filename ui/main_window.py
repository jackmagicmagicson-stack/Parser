"""Main application window."""

from __future__ import annotations

from PySide6.QtGui import QAction
from PySide6.QtWidgets import QMainWindow, QMessageBox

from config.settings import SETTINGS, save_settings
from db.category_db import CategoryDB
from ui.dialogs.settings_dialog import SettingsDialog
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
        self._settings_action.setEnabled(not busy)
        if not busy:
            self._status.set_db_count(self._db.count_cache_rows("checko"))

    def _build_menu(self) -> None:
        file_menu = self.menuBar().addMenu("Файл")
        exit_action = QAction("Выход", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        settings_menu = self.menuBar().addMenu("Настройки")
        self._settings_action = QAction("Параметры парсера…", self)
        self._settings_action.triggered.connect(self._open_settings_dialog)
        settings_menu.addAction(self._settings_action)

    def _open_settings_dialog(self) -> None:
        tab = self.shell.checko_tab
        if tab.is_busy():
            QMessageBox.information(
                self,
                "Настройки",
                "Дождитесь завершения текущей задачи перед изменением параметров.",
            )
            return

        dialog = SettingsDialog(SETTINGS, self)
        if dialog.exec() != SettingsDialog.DialogCode.Accepted:
            return

        dialog.apply_to_settings(SETTINGS)
        save_settings(SETTINGS)
        tab.refresh_parser_settings()
        self._status.set_ready("Настройки сохранены")
