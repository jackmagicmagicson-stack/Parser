"""Flat alphabetical region list with sticky select-all."""

from __future__ import annotations

from PySide6.QtCore import QAbstractListModel, QModelIndex, Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QListView,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ui.components.checklist_delegate import ChecklistItemDelegate


class _RegionListModel(QAbstractListModel):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._rows: list[dict] = []

    def load_regions(self, rows: list[dict]) -> None:
        self.beginResetModel()
        self._rows = sorted(rows, key=lambda r: (r.get("region_name") or "").lower())
        self.endResetModel()

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        if parent.isValid():
            return 0
        return len(self._rows)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or index.row() >= len(self._rows):
            return None
        row = self._rows[index.row()]
        if role == Qt.ItemDataRole.DisplayRole:
            return row.get("region_name") or ""
        if role == Qt.ItemDataRole.UserRole:
            return row
        if role == Qt.ItemDataRole.CheckStateRole:
            return row.get("_checked", Qt.CheckState.Unchecked)
        return None

    def setData(self, index: QModelIndex, value, role: int = Qt.ItemDataRole.EditRole) -> bool:
        if not index.isValid() or role != Qt.ItemDataRole.CheckStateRole:
            return False
        self._rows[index.row()]["_checked"] = value
        self.dataChanged.emit(index, index, [Qt.ItemDataRole.CheckStateRole])
        return True

    def flags(self, index: QModelIndex) -> Qt.ItemFlag:
        if not index.isValid():
            return Qt.ItemFlag.NoItemFlags
        return (
            Qt.ItemFlag.ItemIsEnabled
            | Qt.ItemFlag.ItemIsUserCheckable
            | Qt.ItemFlag.ItemIsSelectable
        )

    def set_all_checked(self, checked: bool) -> None:
        state = Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked
        for row in self._rows:
            row["_checked"] = state
        if self._rows:
            top = self.index(0)
            bottom = self.index(len(self._rows) - 1)
            self.dataChanged.emit(top, bottom, [Qt.ItemDataRole.CheckStateRole])

    def all_checked(self) -> bool:
        return bool(self._rows) and all(
            r.get("_checked") == Qt.CheckState.Checked for r in self._rows
        )

    def any_checked(self) -> bool:
        return any(r.get("_checked") == Qt.CheckState.Checked for r in self._rows)

    def collect_checked_names(self) -> list[str]:
        return [
            r.get("region_name") or ""
            for r in self._rows
            if r.get("_checked") == Qt.CheckState.Checked
        ]

    def collect_checked_rows(self) -> list[dict]:
        out: list[dict] = []
        for r in self._rows:
            if r.get("_checked") != Qt.CheckState.Checked:
                continue
            out.append(
                {k: v for k, v in r.items() if k != "_checked"}
            )
        return out

    def reset_checks(self) -> None:
        for row in self._rows:
            row["_checked"] = Qt.CheckState.Unchecked
        if self._rows:
            top = self.index(0)
            bottom = self.index(len(self._rows) - 1)
            self.dataChanged.emit(top, bottom, [Qt.ItemDataRole.CheckStateRole])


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
        outer.setSpacing(0)

        self._select_all = QCheckBox("Выбрать все")
        self._select_all.setObjectName("SelectAllCheck")
        self._select_all.setTristate(False)
        self._select_all.setEnabled(False)
        self._select_all.stateChanged.connect(self._on_select_all)

        self._select_all_rule = QFrame()
        self._select_all_rule.setObjectName("RegionSelectAllRule")
        self._select_all_rule.setFixedHeight(1)

        self._model = _RegionListModel(self)
        self._list = QListView()
        self._list.setObjectName("StyledList")
        self._list.setModel(self._model)
        self._list.setItemDelegate(ChecklistItemDelegate(self._list))
        self._list.setUniformItemSizes(True)
        self._list.setSelectionMode(QListView.SelectionMode.NoSelection)
        self._list.setEditTriggers(QListView.EditTrigger.NoEditTriggers)
        self._list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._list.setMouseTracking(True)
        self._model.dataChanged.connect(self._on_model_changed)

        self._scroll = QScrollArea()
        self._scroll.setObjectName("RegionFlatListScroll")
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setWidget(self._list)

        outer.addWidget(self._select_all)
        outer.addWidget(self._select_all_rule)
        outer.addWidget(self._scroll, stretch=1)

        self._blocking = False

    def _on_model_changed(self, _top: QModelIndex, _bottom: QModelIndex, _roles) -> None:
        if self._blocking:
            return
        self._sync_select_all()
        self.selection_changed.emit()

    def _on_select_all(self, state: int) -> None:
        if self._blocking:
            return
        checked = Qt.CheckState(state) == Qt.CheckState.Checked
        self._blocking = True
        self._model.set_all_checked(checked)
        self._blocking = False
        self.selection_changed.emit()

    def _sync_select_all(self) -> None:
        if self._model.rowCount() == 0:
            return
        self._blocking = True
        self._select_all.setChecked(self._model.all_checked())
        self._blocking = False

    def load_regions(self, rows: list[dict]) -> None:
        clean = [{**r, "_checked": Qt.CheckState.Unchecked} for r in rows]
        self._model.load_regions(clean)
        self._select_all.setEnabled(bool(rows))
        self._select_all.setChecked(False)

    def collect_checked_names(self) -> list[str]:
        return self._model.collect_checked_names()

    def collect_checked_rows(self) -> list[dict]:
        return self._model.collect_checked_rows()

    def reset(self) -> None:
        self._blocking = True
        self._select_all.setChecked(False)
        self._model.reset_checks()
        self._blocking = False
        self.selection_changed.emit()

    def apply_filter(self, query: str) -> None:
        needle = query.strip().lower()
        for row in range(self._model.rowCount()):
            idx = self._model.index(row, 0)
            name = (self._model.data(idx, Qt.ItemDataRole.DisplayRole) or "").lower()
            hidden = bool(needle) and needle not in name
            self._list.setRowHidden(row, hidden)
        self._list.viewport().update()
