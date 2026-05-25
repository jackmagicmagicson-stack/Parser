"""Unit tests for ActivityAccordion (top-level-only category cache)."""

from __future__ import annotations

import sys
import unittest

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from ui.components.activity_accordion import ActivityAccordion


class TestActivityAccordion(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._app = QApplication.instance() or QApplication(sys.argv)

    def test_top_level_only_categories_are_selectable(self) -> None:
        acc = ActivityAccordion()
        acc.load_categories(
            [
                {"category_code": "F", "category_name": "F Строительство"},
                {"category_code": "G", "category_name": "G Торговля"},
            ]
        )
        self.assertTrue(acc.has_sections())
        self.assertEqual(acc.collect_checked_paths(), [])
        section = acc._sections[0]
        section.set_expanded(True)
        self.assertTrue(section._direct is not None)
        self.assertEqual(section._direct.count(), 1)
        item = section._direct.item(0)
        item.setCheckState(Qt.CheckState.Checked)
        self.assertEqual(acc.collect_checked_paths(), ["F"])


if __name__ == "__main__":
    unittest.main()
