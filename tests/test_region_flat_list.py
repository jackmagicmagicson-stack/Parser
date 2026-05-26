"""Tests for flat region picker."""

from __future__ import annotations

import unittest

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from ui.components.region_flat_list import RegionFlatList

_app = None


def _app() -> QApplication:
    global _app
    if _app is None:
        _app = QApplication([])
    return _app


class RegionFlatListTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        _app()

    def test_select_all_and_collect(self) -> None:
        widget = RegionFlatList()
        rows = [
            {"region_code": "01", "region_name": "Алтай, республика", "district": "СФО"},
            {"region_code": "02", "region_name": "Алтайский край", "district": "СФО"},
            {"region_code": "03", "region_name": "Амурская область", "district": "ДФО"},
        ]
        widget.load_regions(rows)
        widget._select_all.setChecked(True)
        names = widget.collect_checked_names()
        self.assertEqual(len(names), 3)
        self.assertIn("Алтай, республика", names)

    def test_apply_filter_hides_rows(self) -> None:
        widget = RegionFlatList()
        widget.load_regions(
            [
                {"region_code": "01", "region_name": "Москва", "district": ""},
                {"region_code": "02", "region_name": "Московская область", "district": ""},
                {"region_code": "03", "region_name": "Санкт-Петербург", "district": ""},
            ]
        )
        widget.apply_filter("моск")
        self.assertFalse(widget._list.isRowHidden(0))
        self.assertFalse(widget._list.isRowHidden(1))
        self.assertTrue(widget._list.isRowHidden(2))
        widget.apply_filter("")
        self.assertFalse(widget._list.isRowHidden(2))

    def test_reset_clears_selection(self) -> None:
        widget = RegionFlatList()
        widget.load_regions(
            [{"region_code": "01", "region_name": "Тест", "district": ""}]
        )
        widget._model.setData(
            widget._model.index(0),
            Qt.CheckState.Checked,
            Qt.ItemDataRole.CheckStateRole,
        )
        widget.reset()
        self.assertEqual(widget.collect_checked_names(), [])


if __name__ == "__main__":
    unittest.main()
