"""Region picker: 2-level accordion (federal district → subjects, multi-select)."""

from __future__ import annotations

from collections import defaultdict

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QListWidget,
    QListWidgetItem,
    QScrollArea,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

class _DistrictSection(QFrame):
    changed = Signal()
    expand_requested = Signal(object)

    def __init__(self, title: str, regions: list[dict], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._expanded = False
        self._title = title
        count = len(regions)
        header_text = f"{title}  ({count})" if count else title

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self._header = QToolButton()
        self._header.setObjectName("CategoryAccordionHeader")
        self._header.setText(header_text)
        self._header.setCheckable(True)
        self._header.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self._header.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._header.clicked.connect(self._on_header_clicked)
        root.addWidget(self._header)

        self._list = QListWidget()
        self._list.setObjectName("StyledList")
        self._list.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        self._list.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._list.itemChanged.connect(self._on_item_changed)

        for row in regions:
            name = row["region_name"]
            code = row["region_code"]
            item = QListWidgetItem(name)
            item.setToolTip(f"{code} {name}".strip())
            item.setData(Qt.ItemDataRole.UserRole, row)
            item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            self._list.addItem(item)

        self._list.setVisible(False)
        self._list.setMaximumHeight(200)
        root.addWidget(self._list)

    def _on_item_changed(self, _item: QListWidgetItem) -> None:
        self.changed.emit()

    def _on_header_clicked(self) -> None:
        will_open = not self._expanded
        if will_open:
            self.expand_requested.emit(self)
        self.set_expanded(will_open)

    def set_expanded(self, expanded: bool) -> None:
        self._expanded = expanded
        self._header.setChecked(expanded)
        self._list.setVisible(expanded)

    def is_expanded(self) -> bool:
        return self._expanded

    def checked_region_names(self) -> list[str]:
        """Labels for checko modal: «77 Москва» (code + name)."""
        names: list[str] = []
        for i in range(self._list.count()):
            item = self._list.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                row = item.data(Qt.ItemDataRole.UserRole)
                if isinstance(row, dict):
                    code = str(row.get("region_code", "")).strip()
                    name = str(row.get("region_name", item.text())).strip()
                    names.append(f"{code} {name}".strip() if code else name)
                else:
                    names.append(item.text())
        return names

    def reset(self) -> None:
        self._list.blockSignals(True)
        for i in range(self._list.count()):
            self._list.item(i).setCheckState(Qt.CheckState.Unchecked)
        self._list.blockSignals(False)

    def apply_filter(self, needle: str) -> bool:
        any_visible = False
        for i in range(self._list.count()):
            item = self._list.item(i)
            text = item.text().lower()
            row = item.data(Qt.ItemDataRole.UserRole)
            if isinstance(row, dict):
                code = str(row.get("region_code", "")).lower()
            else:
                code = str(row or "").lower()
            visible = not needle or needle in text or needle in code
            item.setHidden(not visible)
            any_visible = any_visible or visible
        self.setVisible(any_visible or not needle)
        self._header.setEnabled(any_visible or not needle)
        if any_visible and needle:
            self.set_expanded(True)
        return any_visible


class RegionAccordion(QWidget):
    selection_changed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("RegionAccordion")

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self._body = QWidget()
        self._layout = QVBoxLayout(self._body)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(6)

        self._scroll.setWidget(self._body)
        outer.addWidget(self._scroll)

        self._sections: list[_DistrictSection] = []

    def has_sections(self) -> bool:
        return bool(self._sections)

    def load_regions(self, rows: list[dict]) -> None:
        while self._layout.count():
            item = self._layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._sections.clear()

        if not rows:
            return

        by_district: dict[str, list[dict]] = defaultdict(list)
        for row in rows:
            district = row.get("district") or "Регионы"
            by_district[district].append(row)

        for district in sorted(by_district.keys()):
            section = _DistrictSection(
                district,
                sorted(by_district[district], key=lambda r: r["region_name"]),
                parent=self._body,
            )
            section.changed.connect(self.selection_changed.emit)
            section.expand_requested.connect(self._on_section_opened)
            self._sections.append(section)
            self._layout.addWidget(section)

        self._layout.addStretch(0)

    def _on_section_opened(self, opened: _DistrictSection) -> None:
        if not opened.is_expanded():
            return
        for section in self._sections:
            if section is not opened:
                section.set_expanded(False)

    def collect_checked_names(self) -> list[str]:
        names: list[str] = []
        for section in self._sections:
            names.extend(section.checked_region_names())
        return names

    def collect_checked_rows(self) -> list[dict]:
        rows: list[dict] = []
        for section in self._sections:
            for i in range(section._list.count()):
                item = section._list.item(i)
                if item.checkState() == Qt.CheckState.Checked:
                    row = item.data(Qt.ItemDataRole.UserRole)
                    if isinstance(row, dict):
                        rows.append(row)
        return rows

    def reset(self) -> None:
        for section in self._sections:
            section.reset()

    def filter(self, query: str) -> None:
        needle = query.strip().lower()
        if not needle:
            for section in self._sections:
                section.apply_filter("")
                section.set_expanded(False)
            return
        for section in self._sections:
            section.apply_filter(needle)
