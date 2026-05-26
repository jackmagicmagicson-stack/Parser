"""Checklist delegate toggles check state on click."""

from __future__ import annotations

import unittest

from PySide6.QtCore import QEvent, QModelIndex, QPoint, Qt
from PySide6.QtGui import QMouseEvent, QStandardItem, QStandardItemModel
from PySide6.QtWidgets import QApplication, QStyleOptionViewItem

from ui.components.checklist_delegate import ChecklistItemDelegate

_app = None


def _app() -> QApplication:
    global _app
    if _app is None:
        _app = QApplication([])
    return _app


class ChecklistDelegateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        _app()

    def test_editor_event_toggles_check(self) -> None:
        model = QStandardItemModel()
        item = QStandardItem("Тест")
        item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable)
        item.setCheckState(Qt.CheckState.Unchecked)
        model.appendRow(item)

        delegate = ChecklistItemDelegate()
        index = model.index(0, 0)
        option = QStyleOptionViewItem()
        option.rect = option.rect.adjusted(0, 0, 200, 30)

        event = QMouseEvent(
            QEvent.Type.MouseButtonRelease,
            QPoint(10, 15),
            QPoint(10, 15),
            Qt.MouseButton.LeftButton,
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier,
        )
        self.assertTrue(delegate.editorEvent(event, model, option, index))
        self.assertEqual(item.checkState(), Qt.CheckState.Checked)

    def test_paint_checked_does_not_raise(self) -> None:
        from PySide6.QtGui import QPainter, QPixmap

        model = QStandardItemModel()
        item = QStandardItem("Тест")
        item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable)
        item.setCheckState(Qt.CheckState.Checked)
        model.appendRow(item)

        pixmap = QPixmap(220, 30)
        pixmap.fill(Qt.GlobalColor.white)
        painter = QPainter(pixmap)
        delegate = ChecklistItemDelegate()
        option = QStyleOptionViewItem()
        option.rect = pixmap.rect()
        delegate.paint(painter, option, model.index(0, 0))
        painter.end()


if __name__ == "__main__":
    unittest.main()
