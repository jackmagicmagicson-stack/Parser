"""Checko.ru tab with filters and background parsing."""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QThreadPool, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QWidget,
)

from config.settings import (
    CARD_PARSER_WORKERS_MIN,
    CARD_PARSER_WORKERS_UI_MAX,
    SETTINGS,
    save_settings,
)
from db.category_db import CategoryDB
from export.csv_exporter import save_companies_csv
from export.json_exporter import save_companies
from parsers.checko_parser import CheckoParser
from parsers.models import TaskParams
from ui.components.activity_accordion import ActivityAccordion
from ui.components.region_flat_list import RegionFlatList
from ui.components.revenue_field import RevenueField
from ui.components.stepper_spin_field import StepperSpinField
from ui.components.search_field import SearchField
from ui.presentation.selection_panel import (
    format_category_selection_paths,
    format_region_selection_count,
)
from ui.presentation.site_filter_layout import build_site_filter_layout
from ui.workers.parse_worker import ParseWorker

logger = logging.getLogger(__name__)


class CheckoTab(QWidget):
    status_message_changed = Signal(str)
    busy_changed = Signal(bool)
    cache_count_changed = Signal(int)

    def __init__(self, category_db: CategoryDB, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._db = category_db
        self._parser = CheckoParser(settings=SETTINGS)
        self._busy = False

        self.activity_accordion = ActivityAccordion()
        self.region_list = RegionFlatList()
        self.category_search = SearchField()
        self.region_search = SearchField()
        self.categories_selected_label = QLabel("Выбрано: —")
        self.categories_reset_btn = QPushButton("Сбросить")
        self.regions_selected_label = QLabel("Выбрано: —")
        self.regions_reset_btn = QPushButton("Сбросить")
        self.status_combo = QComboBox()
        self.revenue_min_spin = RevenueField()
        self.revenue_max_spin = RevenueField()
        self.limit_spin = QSpinBox()
        self.btn_refresh = QPushButton()
        self.btn_run = QPushButton()
        self.export_bitrix_csv_checkbox = QCheckBox("Также сохранить CSV для Bitrix24")
        self.export_bitrix_csv_checkbox.setChecked(
            bool(SETTINGS.get("EXPORT_BITRIX_CSV_DEFAULT", False))
        )

        self.workers_spin = StepperSpinField()
        self.workers_spin.setRange(CARD_PARSER_WORKERS_MIN, CARD_PARSER_WORKERS_UI_MAX)
        self.workers_spin.setFixedWidth(80)
        self.workers_spin.setFixedHeight(32)
        self.workers_label = QLabel("Параллельных браузеров:")
        self.workers_label.setObjectName("FooterOptionLabel")
        self.parser_workers_widget = QWidget()
        workers_row = QHBoxLayout(self.parser_workers_widget)
        workers_row.setContentsMargins(0, 0, 0, 0)
        workers_row.setSpacing(8)
        workers_row.addWidget(self.workers_label)
        workers_row.addWidget(self.workers_spin)

        self.show_browser_checkbox = QCheckBox("Показывать окно браузера")
        self._load_parser_settings_ui()

        self.progress_bar = QProgressBar()

        self._build_ui()
        self._wire_signals()
        self.load_filters()

    def is_busy(self) -> bool:
        return self._busy

    def refresh_parser_settings(self) -> None:
        self._parser = CheckoParser(settings=SETTINGS)

    def sync_parser_settings_ui(self) -> None:
        """Reload footer controls from SETTINGS and refresh parser."""
        self._load_parser_settings_ui()
        self.refresh_parser_settings()

    def _load_parser_settings_ui(self) -> None:
        workers = int(SETTINGS.get("CARD_PARSER_WORKERS", 2))
        workers = max(CARD_PARSER_WORKERS_MIN, min(workers, CARD_PARSER_WORKERS_UI_MAX))
        show_browser = not bool(SETTINGS.get("CHROME_HEADLESS", False))

        self.workers_spin.blockSignals(True)
        self.show_browser_checkbox.blockSignals(True)
        try:
            self.workers_spin.setValue(workers)
            self.show_browser_checkbox.setChecked(show_browser)
        finally:
            self.workers_spin.blockSignals(False)
            self.show_browser_checkbox.blockSignals(False)

    def _apply_parser_settings(self) -> None:
        if self._busy:
            return
        workers = self.workers_spin.value()
        SETTINGS["CARD_PARSER_WORKERS"] = workers
        SETTINGS["CARD_PARSER_WORKERS_MAX"] = workers
        SETTINGS["CHROME_HEADLESS"] = not self.show_browser_checkbox.isChecked()
        save_settings(SETTINGS)
        self.refresh_parser_settings()

    def _set_parser_settings_enabled(self, enabled: bool) -> None:
        self.workers_spin.setEnabled(enabled)
        self.workers_label.setEnabled(enabled)
        self.show_browser_checkbox.setEnabled(enabled)

    def _build_ui(self) -> None:
        self.status_combo.addItems(["Действующее", "Недействующее", "Все"])
        self.category_search.setPlaceholderText("Поиск по категориям...")
        self.region_search.setPlaceholderText("Поиск по регионам...")
        self.revenue_min_spin.setRange(0, 999_999)
        self.revenue_min_spin.setDecimals(2)
        self.revenue_max_spin.setRange(0, 999_999)
        self.revenue_max_spin.setDecimals(2)
        self.limit_spin.setRange(1, 10_000)
        self.limit_spin.setValue(int(SETTINGS.get("DEFAULT_LIMIT", 50)))

        build_site_filter_layout(
            self,
            activity_accordion=self.activity_accordion,
            regions_list=self.region_list,
            category_search=self.category_search,
            region_search=self.region_search,
            categories_selected_label=self.categories_selected_label,
            categories_reset_btn=self.categories_reset_btn,
            regions_selected_label=self.regions_selected_label,
            regions_reset_btn=self.regions_reset_btn,
            status_combo=self.status_combo,
            revenue_min_spin=self.revenue_min_spin,
            revenue_max_spin=self.revenue_max_spin,
            limit_spin=self.limit_spin,
            btn_refresh=self.btn_refresh,
            btn_run=self.btn_run,
            progress_bar=self.progress_bar,
            export_bitrix_csv_checkbox=self.export_bitrix_csv_checkbox,
            parser_workers_widget=self.parser_workers_widget,
            show_browser_checkbox=self.show_browser_checkbox,
        )

    def _wire_signals(self) -> None:
        self.btn_refresh.clicked.connect(self._on_refresh_categories)
        self.btn_run.clicked.connect(self._on_run_task)
        self.workers_spin.valueChanged.connect(self._apply_parser_settings)
        self.show_browser_checkbox.toggled.connect(self._apply_parser_settings)
        self.activity_accordion.selection_changed.connect(self._update_activity_selection_label)
        self.region_list.selection_changed.connect(self._update_region_selection_label)
        self.category_search.textChanged.connect(self.activity_accordion.filter)
        self.region_search.textChanged.connect(self.region_list.apply_filter)
        self.categories_reset_btn.clicked.connect(self._reset_activities)
        self.regions_reset_btn.clicked.connect(self._reset_regions)

    def _emit_status(self, message: str, *, busy: bool | None = None) -> None:
        is_busy = self._busy if busy is None else busy
        self.status_message_changed.emit(message)
        if is_busy:
            self.busy_changed.emit(True)
        elif busy is False:
            self.busy_changed.emit(False)

    def _refresh_cache_count(self) -> None:
        count = self._db.count_cache_rows("checko")
        self.cache_count_changed.emit(count)

    def _update_activity_selection_label(self) -> None:
        paths = self.activity_accordion.collect_checked_paths()
        self.categories_selected_label.setText(format_category_selection_paths(paths))

    def _update_region_selection_label(self) -> None:
        count = len(self.region_list.collect_checked_names())
        self.regions_selected_label.setText(format_region_selection_count(count))

    def _reset_activities(self) -> None:
        self.activity_accordion.reset()
        self.category_search.clear()
        self._update_activity_selection_label()

    def _reset_regions(self) -> None:
        self.region_list.reset()
        self._update_region_selection_label()

    def load_filters(self) -> None:
        categories = self._db.load_categories_for_site("checko")
        regions = self._db.load_regions_for_site("checko")
        self.activity_accordion.load_categories(categories)
        self.region_list.load_regions(regions)
        self._update_activity_selection_label()
        self._update_region_selection_label()
        self._refresh_cache_count()

        if not categories:
            self._emit_status(
                "Виды деятельности не загружены. Нажмите «Обновить категории»."
            )
        else:
            self._emit_status("Готов к работе")

    def _set_busy(self, busy: bool) -> None:
        self._busy = busy
        self.btn_refresh.setEnabled(not busy)
        self.btn_run.setEnabled(not busy)
        self._set_parser_settings_enabled(not busy)
        self.progress_bar.setVisible(busy)
        self.busy_changed.emit(busy)
        if busy:
            self.progress_bar.setRange(0, 0)
        else:
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(0)

    def _status_combo_value(self) -> str:
        text = self.status_combo.currentText().strip().lower()
        if text == "все":
            return ""
        return text

    def _on_refresh_categories(self) -> None:
        if self._busy:
            return
        self._set_busy(True)
        self._emit_status("Обновление категорий и регионов…", busy=True)

        worker = ParseWorker(self._parser.fetch_filters)
        worker.signals.progress.connect(self._on_progress)
        worker.signals.finished.connect(self._on_refresh_finished)
        worker.signals.error.connect(self._on_error)
        QThreadPool.globalInstance().start(worker)

    def _on_refresh_finished(self, data: tuple) -> None:
        self._set_busy(False)
        categories, regions = data if isinstance(data, tuple) else ([], [])
        if categories:
            self._db.save_categories_for_site("checko", categories)
        if regions:
            save_rows = [
                {
                    k: v
                    for k, v in r.items()
                    if k in ("region_code", "region_name", "district")
                }
                for r in regions
            ]
            self._db.save_regions_for_site("checko", save_rows)
        self.load_filters()
        self._emit_status(
            f"Загружено: {len(categories)} видов деятельности, {len(regions)} регионов"
        )

    def _on_run_task(self) -> None:
        if self._busy:
            return

        activity_paths = self.activity_accordion.collect_checked_paths()
        if not activity_paths:
            QMessageBox.warning(self, "Проверка", "Выберите хотя бы один вид деятельности.")
            return

        region_rows = self.region_list.collect_checked_rows()
        regions = self.region_list.collect_checked_names()
        if not regions:
            QMessageBox.warning(self, "Проверка", "Выберите хотя бы один регион.")
            return

        if not self.activity_accordion.has_sections():
            QMessageBox.warning(
                self, "Проверка", "Обновите виды деятельности перед запуском задачи."
            )
            return

        activity_labels = self._activity_labels_for_paths(activity_paths)
        params = self._collect_params(
            activity_paths, regions, region_rows, activity_labels
        )
        self._set_busy(True)
        self._emit_status("Запуск задачи…", busy=True)

        worker = ParseWorker(self._parser.run_task, params)
        worker.signals.progress.connect(self._on_progress)
        worker.signals.finished.connect(self._on_task_finished)
        worker.signals.error.connect(self._on_error)
        QThreadPool.globalInstance().start(worker)

    def _activity_labels_for_paths(self, paths: list[str]) -> list[str]:
        rows = self._db.load_categories_for_site("checko")
        by_code = {r["category_code"]: r["category_name"] for r in rows}
        return [by_code.get(path, path.split("/")[-1]) for path in paths]

    def _collect_params(
        self,
        activity_paths: list[str],
        regions: list[str],
        region_rows: list[dict] | None = None,
        activity_labels: list[str] | None = None,
    ) -> TaskParams:
        return TaskParams(
            site="checko",
            activity_paths=activity_paths,
            activity_labels=activity_labels or [],
            regions=regions,
            region_specs=region_rows or [],
            status=self._status_combo_value(),
            okved_filter="",
            revenue_min_mln=self.revenue_min_spin.value(),
            revenue_max_mln=self.revenue_max_spin.value(),
            limit=self.limit_spin.value(),
        )

    def _on_progress(self, pct: int, message: str) -> None:
        if self.progress_bar.maximum() == 0:
            self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(pct)
        self.status_message_changed.emit(message)
        logger.info("checko: %s%% %s", pct, message)

    def _on_task_finished(self, records: list) -> None:
        self._set_busy(False)
        path = self._prompt_save_json_path()
        if path is None:
            self._emit_status("Сохранение отменено")
            return
        save_companies(records, path)
        message = f"Сохранено {len(records)} компаний:\n{path}"
        if self.export_bitrix_csv_checkbox.isChecked():
            csv_path = path.with_suffix(".csv")
            save_companies_csv(records, csv_path, source_filename=path.name)
            message += f"\n\nCSV для Bitrix24:\n{csv_path}"
        self._emit_status(f"Сохранено: {path.name}")
        QMessageBox.information(self, "Готово", message)

    def _on_error(self, message: str) -> None:
        self._set_busy(False)
        self.status_message_changed.emit(f"Ошибка: {message}")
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
