"""Checko.ru tab with filters and background parsing."""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, QThreadPool
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
    QFileDialog,
)

from config.settings import SETTINGS
from db.category_db import CategoryDB
from export.json_exporter import save_companies
from parsers.checko_parser import CheckoParser
from parsers.models import TaskParams
from ui.workers.parse_worker import ParseWorker

logger = logging.getLogger(__name__)


class CheckoTab(QWidget):
    def __init__(self, category_db: CategoryDB, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._db = category_db
        self._parser = CheckoParser()
        self._busy = False
        self._build_ui()
        self.load_filters()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        self.hint_label = QLabel()
        self.hint_label.setWordWrap(True)
        layout.addWidget(self.hint_label)

        filters = QGroupBox("Фильтры")
        form = QFormLayout(filters)

        self.category_combo = QComboBox()
        form.addRow("Категория:", self.category_combo)

        self.regions_list = QListWidget()
        self.regions_list.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        form.addRow("Регионы:", self.regions_list)

        self.status_combo = QComboBox()
        self.status_combo.addItems(["действующее", "недействующее", "все"])
        form.addRow("Статус:", self.status_combo)

        self.okved_edit = QLineEdit()
        self.okved_edit.setPlaceholderText("41.20, 43.21")
        form.addRow("ОКВЭД (фильтр):", self.okved_edit)

        revenue_row = QHBoxLayout()
        self.revenue_min_spin = QDoubleSpinBox()
        self.revenue_min_spin.setRange(0, 999_999)
        self.revenue_min_spin.setDecimals(2)
        self.revenue_max_spin = QDoubleSpinBox()
        self.revenue_max_spin.setRange(0, 999_999)
        self.revenue_max_spin.setDecimals(2)
        revenue_row.addWidget(self.revenue_min_spin)
        revenue_row.addWidget(QLabel("—"))
        revenue_row.addWidget(self.revenue_max_spin)
        revenue_row.addWidget(QLabel("млн руб."))
        form.addRow("Выручка:", revenue_row)

        self.limit_spin = QSpinBox()
        self.limit_spin.setRange(1, 10_000)
        self.limit_spin.setValue(int(SETTINGS.get("DEFAULT_LIMIT", 50)))
        form.addRow("Количество компаний:", self.limit_spin)

        layout.addWidget(filters)

        buttons = QHBoxLayout()
        self.btn_refresh = QPushButton("Обновить категории")
        self.btn_run = QPushButton("Запустить задачу")
        self.btn_refresh.clicked.connect(self._on_refresh_categories)
        self.btn_run.clicked.connect(self._on_run_task)
        buttons.addWidget(self.btn_refresh)
        buttons.addWidget(self.btn_run)
        layout.addLayout(buttons)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)

        self.status_label = QLabel("Готово")
        layout.addWidget(self.status_label)
        layout.addStretch()

        self._update_hint()

    def _update_hint(self) -> None:
        if self.category_combo.count() == 0:
            self.hint_label.setText("Категории не загружены. Нажмите «Обновить категории».")
        else:
            self.hint_label.setText("")

    def load_filters(self) -> None:
        """Load categories and regions from SQLite."""
        self.category_combo.clear()
        for row in self._db.load_categories_for_site("checko"):
            self.category_combo.addItem(row["category_name"], row["category_code"])

        self.regions_list.clear()
        for row in self._db.load_regions_for_site("checko"):
            item = QListWidgetItem(row["region_name"])
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            item.setData(Qt.ItemDataRole.UserRole, row["region_code"])
            self.regions_list.addItem(item)

        self._update_hint()

    def _set_busy(self, busy: bool) -> None:
        self._busy = busy
        self.btn_refresh.setEnabled(not busy)
        self.btn_run.setEnabled(not busy)
        if busy:
            self.progress_bar.setRange(0, 0)
        else:
            self.progress_bar.setRange(0, 100)

    def _on_refresh_categories(self) -> None:
        if self._busy:
            return
        self._set_busy(True)
        self.status_label.setText("Обновление категорий и регионов…")

        def _fetch():
            categories = self._parser.fetch_categories()
            regions = self._parser.fetch_regions()
            return {"categories": categories, "regions": regions}

        worker = ParseWorker(_fetch)
        worker.signals.progress.connect(self._on_progress)
        worker.signals.finished.connect(self._on_refresh_finished)
        worker.signals.error.connect(self._on_error)
        QThreadPool.globalInstance().start(worker)

    def _on_refresh_finished(self, data: dict) -> None:
        self._set_busy(False)
        categories = data.get("categories", [])
        regions = data.get("regions", [])
        if categories:
            self._db.save_categories_for_site("checko", categories)
        if regions:
            self._db.save_regions_for_site("checko", regions)
        self.load_filters()
        self.progress_bar.setValue(100)
        self.status_label.setText(
            f"Загружено: {len(categories)} категорий, {len(regions)} регионов"
        )

    def _on_run_task(self) -> None:
        if self._busy:
            return

        regions = self._selected_regions()
        if not regions:
            QMessageBox.warning(self, "Проверка", "Выберите хотя бы один регион.")
            return

        if self.category_combo.count() == 0:
            QMessageBox.warning(self, "Проверка", "Обновите категории перед запуском задачи.")
            return

        params = self._collect_params(regions)
        self._set_busy(True)
        self.status_label.setText("Запуск задачи…")

        worker = ParseWorker(self._parser.run_task, params)
        worker.signals.progress.connect(self._on_progress)
        worker.signals.finished.connect(self._on_task_finished)
        worker.signals.error.connect(self._on_error)
        QThreadPool.globalInstance().start(worker)

    def _selected_regions(self) -> list[str]:
        names = []
        for i in range(self.regions_list.count()):
            item = self.regions_list.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                names.append(item.text())
        return names

    def _collect_params(self, regions: list[str]) -> TaskParams:
        status = self.status_combo.currentText()
        if status == "все":
            status = ""
        return TaskParams(
            site="checko",
            category_code=self.category_combo.currentData() or self.category_combo.currentText(),
            regions=regions,
            status=status,
            okved_filter=self.okved_edit.text().strip(),
            revenue_min_mln=self.revenue_min_spin.value(),
            revenue_max_mln=self.revenue_max_spin.value(),
            limit=self.limit_spin.value(),
        )

    def _on_progress(self, pct: int, message: str) -> None:
        if self.progress_bar.maximum() == 0:
            self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(pct)
        self.status_label.setText(message)
        logger.info("checko: %s%% %s", pct, message)

    def _on_task_finished(self, records: list) -> None:
        self._set_busy(False)
        self.progress_bar.setValue(95)
        path = self._prompt_save_json_path()
        if path is None:
            self.status_label.setText("Сохранение отменено")
            self.progress_bar.setValue(0)
            return
        save_companies(records, path)
        self.progress_bar.setValue(100)
        self.status_label.setText(f"Сохранено: {path}")
        QMessageBox.information(self, "Готово", f"Сохранено {len(records)} компаний:\n{path}")

    def _on_error(self, message: str) -> None:
        self._set_busy(False)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.status_label.setText(f"Ошибка: {message}")
        logger.error("checko task error: %s", message)
        QMessageBox.warning(self, "Ошибка парсинга", message)

    def _prompt_save_json_path(self) -> Path | None:
        default_name = f"checko_{datetime.now():%Y%m%d_%H%M%S}.json"
        default_dir = str(Path(SETTINGS["OUTPUT_DIR"]))
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Сохранить результат",
            str(Path(default_dir) / default_name),
            "JSON (*.json)",
        )
        return Path(path) if path else None
