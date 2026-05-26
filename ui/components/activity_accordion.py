"""Activity type picker (вид деятельности): 3-level accordion with multi-select checkboxes."""

from __future__ import annotations

import re
from collections import defaultdict

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QCursor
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

from ui.components.checklist_delegate import ChecklistItemDelegate

_OKVED_LEAF = re.compile(r"^\d{2}\.\d")
_CHEVRON_COLLAPSED = "  ▸  "
_CHEVRON_EXPANDED = "  ▾  "


def _activity_path_level(code: str) -> int:
    """1 = section (F), 2 = group (F/41), 3 = leaf (F/41.20)."""
    parts = code.split("/")
    if len(parts) <= 1:
        return 1
    tail = parts[-1]
    if _OKVED_LEAF.match(tail) or len(parts) >= 3:
        return 3
    return 2


def _activity_subgroup_key(code: str, top: str) -> str:
    """Parent path for level-3 OKVED leaves (F/41.20 → F/41)."""
    parts = code.split("/")
    if len(parts) < 2:
        return top
    head, tail = parts[0], parts[1]
    if _OKVED_LEAF.match(tail):
        class_code = tail.split(".", 1)[0]
        return f"{head}/{class_code}"
    if len(parts) >= 3:
        return "/".join(parts[:2])
    return code


def _section_display(top: str, title: str, leaf_count: int) -> str:
    """Reference-style: «B  Добыча полезных ископаемых  (12)»."""
    parts = title.split(None, 1)
    if len(parts) == 2 and len(parts[0]) == 1 and parts[0].isalpha():
        letter, name = parts[0].upper(), parts[1]
    elif len(top) == 1 and top.isalpha():
        letter, name = top.upper(), title
    else:
        letter, name = (top[:1].upper() if top else "?"), title
    return f"{letter}  {name}  ({leaf_count})"


def _header_with_chevron(body: str, expanded: bool) -> str:
    prefix = _CHEVRON_EXPANDED if expanded else _CHEVRON_COLLAPSED
    return prefix + body


class _CheckList(QListWidget):
    """Leaf level: checkboxes only."""

    changed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("StyledList")
        self.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        self.setItemDelegate(ChecklistItemDelegate(self))
        self.setUniformItemSizes(True)
        self.itemChanged.connect(self._on_item_changed)

    def _on_item_changed(self, _item: QListWidgetItem) -> None:
        self.changed.emit()
        self.viewport().update()

    def checked_paths(self) -> list[str]:
        paths: list[str] = []
        for i in range(self.count()):
            item = self.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                path = item.data(Qt.ItemDataRole.UserRole)
                if path:
                    paths.append(str(path))
        return paths

    def reset(self) -> None:
        self.blockSignals(True)
        for i in range(self.count()):
            self.item(i).setCheckState(Qt.CheckState.Unchecked)
        self.blockSignals(False)
        self.viewport().update()

    def apply_filter(self, needle: str) -> bool:
        self.setProperty("filter_needle", needle)
        any_visible = False
        for i in range(self.count()):
            item = self.item(i)
            text = item.text().lower()
            path = str(item.data(Qt.ItemDataRole.UserRole) or "").lower()
            visible = not needle or needle in text or needle in path
            item.setHidden(not visible)
            any_visible = any_visible or visible
        self.viewport().update()
        return any_visible


class _SubSection(QFrame):
    """Level 2: subgroup header + leaf checklist (level 3)."""

    changed = Signal()

    def __init__(self, title: str, rows: list[dict], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._expanded = False
        self._title_body = title
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 0, 0, 4)
        root.setSpacing(0)

        self._header = QToolButton()
        self._header.setObjectName("ActivityAccordionSubHeader")
        self._header.setText(_header_with_chevron(self._title_body, False))
        self._header.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self._header.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._header.setMinimumHeight(32)
        self._header.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self._header.clicked.connect(self._toggle)
        root.addWidget(self._header)

        self._list = _CheckList()
        for row in rows:
            code = row["category_code"]
            name = row["category_name"]
            item = QListWidgetItem(name)
            item.setToolTip(name)
            item.setData(Qt.ItemDataRole.UserRole, code)
            item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            self._list.addItem(item)
        self._list.changed.connect(self.changed.emit)
        self._list.setVisible(False)
        self._list.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        root.addWidget(self._list)

    def _toggle(self) -> None:
        self.set_expanded(not self._expanded)

    def set_expanded(self, expanded: bool) -> None:
        self._expanded = expanded
        self._list.setVisible(expanded)
        self._header.setText(_header_with_chevron(self._title_body, expanded))

    def checked_paths(self) -> list[str]:
        return self._list.checked_paths()

    def reset(self) -> None:
        self._list.reset()

    def apply_filter(self, needle: str) -> bool:
        visible = self._list.apply_filter(needle)
        self.setVisible(visible or not needle)
        if visible and needle:
            self.set_expanded(True)
        return visible


class _TopSection(QFrame):
    """Level 1: letter/section + nested subsections or direct leaves."""

    changed = Signal()

    def __init__(
        self,
        top: str,
        title: str,
        subgroups: dict[str, list[dict]],
        direct_leaves: list[dict],
        path_names: dict[str, str] | None = None,
        *,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("ActivityAccordionSection")
        self._expanded = False
        leaf_count = sum(len(v) for v in subgroups.values()) + len(direct_leaves)
        self._title_body = _section_display(top, title, leaf_count)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self._header = QToolButton()
        self._header.setObjectName("ActivityAccordionHeader")
        self._header.setText(_header_with_chevron(self._title_body, False))
        self._header.setToolTip(title)
        self._header.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self._header.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._header.setMinimumHeight(34)
        self._header.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self._header.clicked.connect(self._on_header_clicked)
        root.addWidget(self._header)

        self._body = QWidget()
        body_layout = QVBoxLayout(self._body)
        body_layout.setContentsMargins(4, 0, 0, 0)
        body_layout.setSpacing(4)

        self._subs: list[_SubSection] = []
        names = path_names or {}
        for sub_key in sorted(subgroups.keys()):
            sub_rows = sorted(subgroups[sub_key], key=lambda r: r["category_code"])
            sub_title = names.get(sub_key) or (
                sub_rows[0]["category_name"] if sub_rows else sub_key
            )
            sub = _SubSection(sub_title, sub_rows, parent=self._body)
            sub.changed.connect(self.changed.emit)
            self._subs.append(sub)
            body_layout.addWidget(sub)

        if direct_leaves:
            self._direct = _CheckList(parent=self._body)
            for row in direct_leaves:
                item = QListWidgetItem(row["category_name"])
                item.setToolTip(row["category_name"])
                item.setData(Qt.ItemDataRole.UserRole, row["category_code"])
                item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(Qt.CheckState.Unchecked)
                self._direct.addItem(item)
            self._direct.changed.connect(self.changed.emit)
            self._direct.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
            body_layout.addWidget(self._direct)
        else:
            self._direct = None

        self._body.setVisible(False)
        root.addWidget(self._body)
        self._header.setProperty("expanded", False)

    def _on_header_clicked(self) -> None:
        self.set_expanded(not self._expanded)

    def set_expanded(self, expanded: bool) -> None:
        self._expanded = expanded
        self._body.setVisible(expanded)
        self._header.setText(_header_with_chevron(self._title_body, expanded))
        self._header.setProperty("expanded", expanded)
        self._header.style().unpolish(self._header)
        self._header.style().polish(self._header)

    def is_expanded(self) -> bool:
        return self._expanded

    def checked_paths(self) -> list[str]:
        paths: list[str] = []
        for sub in self._subs:
            paths.extend(sub.checked_paths())
        if self._direct:
            paths.extend(self._direct.checked_paths())
        return paths

    def reset(self) -> None:
        for sub in self._subs:
            sub.reset()
        if self._direct:
            self._direct.reset()

    def apply_filter(self, needle: str) -> None:
        if not needle:
            for sub in self._subs:
                sub.setVisible(True)
                sub.apply_filter("")
            if self._direct:
                self._direct.apply_filter("")
            self._header.setEnabled(True)
            return

        any_visible = False
        for sub in self._subs:
            if sub.apply_filter(needle):
                any_visible = True
        if self._direct and self._direct.apply_filter(needle):
            any_visible = True
        self._header.setEnabled(any_visible)
        if any_visible:
            self.set_expanded(True)


class ActivityAccordion(QWidget):
    """Vertical accordion: section → subgroup → activity checkboxes (multi-select)."""

    selection_changed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("ActivityAccordion")
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        self._scroll = QScrollArea()
        self._scroll.setObjectName("ActivityAccordionScroll")
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self._body = QWidget()
        self._layout = QVBoxLayout(self._body)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(6)

        self._scroll.setWidget(self._body)
        outer.addWidget(self._scroll)

        self._sections: list[_TopSection] = []
        self._all_codes: list[str] = []

    def has_sections(self) -> bool:
        return bool(self._sections)

    def all_category_codes(self) -> list[str]:
        return list(self._all_codes)

    def load_categories(self, rows: list[dict]) -> None:
        while self._layout.count():
            item = self._layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._sections.clear()

        if not rows:
            self._all_codes = []
            return

        self._all_codes = [row["category_code"] for row in rows]
        by_top: dict[str, list[dict]] = defaultdict(list)
        for row in rows:
            top = row["category_code"].split("/")[0]
            by_top[top].append(row)

        by_path = {row["category_code"]: row["category_name"] for row in rows}

        for top in sorted(by_top.keys()):
            group_rows = sorted(by_top[top], key=lambda r: r["category_code"])
            title = by_path.get(top, top)

            subgroups: dict[str, list[dict]] = defaultdict(list)
            direct_leaves: list[dict] = []
            codes_in_group = {r["category_code"] for r in group_rows}

            has_deeper = any(
                r["category_code"] != top and r["category_code"].startswith(f"{top}/")
                for r in group_rows
            )
            for row in group_rows:
                code = row["category_code"]
                if code == top:
                    if not has_deeper:
                        direct_leaves.append(row)
                    continue
                level = _activity_path_level(code)
                if level >= 3:
                    sub_key = _activity_subgroup_key(code, top)
                    subgroups[sub_key].append(row)
                elif level == 2:
                    if any(
                        other != code
                        and other.startswith(f"{code}/")
                        and _activity_path_level(other) >= 3
                        for other in codes_in_group
                    ):
                        subgroups[code]
                    else:
                        direct_leaves.append(row)
                else:
                    direct_leaves.append(row)

            section = _TopSection(
                top,
                title,
                dict(subgroups),
                direct_leaves,
                path_names=by_path,
                parent=self._body,
            )
            section.changed.connect(self.selection_changed.emit)
            self._sections.append(section)
            self._layout.addWidget(section)

        self._layout.addStretch(0)

    def collect_checked_paths(self) -> list[str]:
        paths: list[str] = []
        for section in self._sections:
            paths.extend(section.checked_paths())
        return paths

    def reset(self) -> None:
        for section in self._sections:
            section.reset()

    def filter(self, query: str) -> None:
        needle = query.strip().lower()
        if not needle:
            for section in self._sections:
                section.apply_filter("")
            return
        for section in self._sections:
            section.apply_filter(needle)
