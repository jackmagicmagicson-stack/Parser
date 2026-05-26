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

    def test_three_level_hierarchy(self) -> None:
        acc = ActivityAccordion()
        acc.load_categories(
            [
                {"category_code": "F", "category_name": "F Строительство"},
                {"category_code": "F/41", "category_name": "41 Работы строительные"},
                {
                    "category_code": "F/41.20",
                    "category_name": "41.20 Строительство жилых зданий",
                },
                {
                    "category_code": "F/41.21",
                    "category_name": "41.21 Строительство нежилых зданий",
                },
            ]
        )
        section = acc._sections[0]
        section.set_expanded(True)
        self.assertEqual(len(section._subs), 1)
        sub = section._subs[0]
        sub.set_expanded(True)
        self.assertEqual(sub._list.count(), 2)
        sub._list.item(0).setCheckState(Qt.CheckState.Checked)
        self.assertEqual(acc.collect_checked_paths(), ["F/41.20"])

    def test_multiple_sections_can_stay_expanded(self) -> None:
        acc = ActivityAccordion()
        acc.load_categories(
            [
                {"category_code": "A", "category_name": "A Сельское"},
                {"category_code": "B", "category_name": "B Добыча"},
            ]
        )
        acc._sections[0].set_expanded(True)
        acc._sections[1].set_expanded(True)
        self.assertTrue(acc._sections[0].is_expanded())
        self.assertTrue(acc._sections[1].is_expanded())

    def test_section_header_reference_format(self) -> None:
        acc = ActivityAccordion()
        acc.load_categories(
            [{"category_code": "B", "category_name": "B Добыча полезных ископаемых"}]
        )
        section = acc._sections[0]
        self.assertEqual(section.section_letter, "B")
        self.assertIn("Добыча полезных ископаемых", section._header._name.text())
        self.assertEqual(section._header._count.text(), "(1)")

    def test_empty_categories_placeholder(self) -> None:
        acc = ActivityAccordion()
        acc.load_categories([])
        self.assertFalse(acc.has_sections())
        self.assertFalse(acc._empty.isHidden())
        self.assertTrue(acc._scroll.isHidden())


if __name__ == "__main__":
    unittest.main()
