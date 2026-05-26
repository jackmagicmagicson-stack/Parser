"""Flat alphabetical region list with select-all."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)


class RegionFlatList(QWidget):
    selection_changed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("RegionFlatList")
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        self._scroll = QScrollArea()
        self._scroll.setObjectName("RegionFlatListScroll")
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self._body = QWidget()
        self._layout = QVBoxLayout(self._body)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(2)

        self._select_all = QCheckBox("Выбрать все")
        self._select_all.setObjectName("SelectAllCheck")
        self._select_all.setTristate(False)
        self._select_all.setEnabled(False)
        self._select_all.stateChanged.connect(self._on_select_all)
        self._layout.addWidget(self._select_all)

        self._scroll.setWidget(self._body)
        outer.addWidget(self._scroll)

        self._region_checks: list[QCheckBox] = []
        self._blocking = False

    def load_regions(self, rows: list[dict]) -> None:
        self._clear_region_checks()
        if not rows:
            self._select_all.setEnabled(False)
            self._select_all.setChecked(False)
            return

        self._select_all.setEnabled(True)
        self._select_all.setChecked(False)

        sorted_rows = sorted(rows, key=lambda r: (r.get("region_name") or "").lower())
        for row in sorted_rows:
            name = row.get("region_name") or ""
            cb = QCheckBox(name)
            cb.setProperty("region_row", row)
            cb.stateChanged.connect(self._on_region_changed)
            self._region_checks.append(cb)
            self._layout.insertWidget(self._layout.count(), cb)

    def _clear_region_checks(self) -> None:
        self._blocking = True
        for cb in self._region_checks:
            try:
                cb.stateChanged.disconnect(self._on_region_changed)
            except (TypeError, RuntimeError):
                pass
            self._layout.removeWidget(cb)
            cb.deleteLater()
        self._region_checks.clear()
        self._blocking = False

    def _on_select_all(self, state: int) -> None:
        if self._blocking:
            return
        checked = Qt.CheckState(state) == Qt.CheckState.Checked
        self._blocking = True
        for cb in self._region_checks:
            cb.setChecked(checked)
        self._blocking = False
        self.selection_changed.emit()

    def _on_region_changed(self, _state: int) -> None:
        if self._blocking:
            return
        self._sync_select_all()
        self.selection_changed.emit()

    def _sync_select_all(self) -> None:
        if not self._region_checks:
            return
        all_on = all(cb.isChecked() for cb in self._region_checks)
        self._blocking = True
        self._select_all.setChecked(all_on)
        self._blocking = False

    def collect_checked_names(self) -> list[str]:
        return [cb.text() for cb in self._region_checks if cb.isChecked()]

    def collect_checked_rows(self) -> list[dict]:
        rows: list[dict] = []
        for cb in self._region_checks:
            if cb.isChecked():
                row = cb.property("region_row")
                if isinstance(row, dict):
                    rows.append(row)
        return rows

    def reset(self) -> None:
        self._blocking = True
        self._select_all.setChecked(False)
        for cb in self._region_checks:
            cb.setChecked(False)
        self._blocking = False
        self.selection_changed.emit()
