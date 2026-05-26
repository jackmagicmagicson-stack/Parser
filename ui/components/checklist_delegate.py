"""Checklist row: checkbox + elided text with optional search highlight."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QModelIndex, QRect, QSize, Qt
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPalette, QPen, QTextDocument
from PySide6.QtWidgets import QApplication, QStyle, QStyledItemDelegate, QStyleOptionViewItem

from ui.presentation.text_highlight import highlight_plain
from ui.theme.tokens import ACCENT, BORDER_STRONG, SURFACE_BG, SURFACE_HOVER, SURFACE_SELECTED, TEXT_ON_ACCENT

_CHECKBOX_SIZE = 16
_CHECKBOX_MARGIN_LEFT = 6


def _checkbox_rect(item_rect: QRect) -> QRect:
    y = item_rect.top() + (item_rect.height() - _CHECKBOX_SIZE) // 2
    return QRect(item_rect.left() + _CHECKBOX_MARGIN_LEFT, y, _CHECKBOX_SIZE, _CHECKBOX_SIZE)


def _paint_checkbox(painter: QPainter, rect: QRect, checked: bool) -> None:
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    box = rect.adjusted(0, 0, -1, -1)
    if checked:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(ACCENT))
        painter.drawRoundedRect(box, 4, 4)
        painter.setPen(QPen(QColor(TEXT_ON_ACCENT), 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        cx = box.center().x()
        cy = box.center().y()
        painter.drawLine(cx - 4, cy, cx - 1, cy + 3)
        painter.drawLine(cx - 1, cy + 3, cx + 5, cy - 4)
    else:
        painter.setPen(QColor(BORDER_STRONG))
        painter.setBrush(QColor(SURFACE_BG))
        painter.drawRoundedRect(box, 4, 4)
    painter.restore()


class ChecklistItemDelegate(QStyledItemDelegate):
    ROW_HEIGHT = 30

    def sizeHint(self, option: QStyleOptionViewItem, index: QModelIndex) -> QSize:
        return QSize(option.rect.width(), self.ROW_HEIGHT)

    def editorEvent(
        self,
        event: QEvent,
        model,
        option: QStyleOptionViewItem,
        index: QModelIndex,
    ) -> bool:
        if not index.isValid():
            return False
        if not (index.flags() & Qt.ItemFlag.ItemIsUserCheckable):
            return super().editorEvent(event, model, option, index)
        if event.type() != QEvent.Type.MouseButtonRelease:
            return False
        if not isinstance(event, QMouseEvent):
            return False
        if event.button() != Qt.MouseButton.LeftButton:
            return False

        state = index.data(Qt.ItemDataRole.CheckStateRole)
        new_state = (
            Qt.CheckState.Unchecked
            if state == Qt.CheckState.Checked
            else Qt.CheckState.Checked
        )
        return bool(
            model.setData(index, new_state, Qt.ItemDataRole.CheckStateRole)
        )

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index: QModelIndex) -> None:
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)

        widget = opt.widget
        needle = ""
        if widget is not None:
            needle = str(widget.property("filter_needle") or "")

        checked = index.data(Qt.ItemDataRole.CheckStateRole) == Qt.CheckState.Checked
        if checked:
            painter.fillRect(opt.rect, QColor(SURFACE_SELECTED))
        elif opt.state & QStyle.StateFlag.State_MouseOver:
            painter.fillRect(opt.rect, QColor(SURFACE_HOVER))

        check_rect = _checkbox_rect(opt.rect)
        _paint_checkbox(painter, check_rect, checked)

        text_left = check_rect.right() + 8
        text_rect = QRect(
            text_left,
            opt.rect.top(),
            max(opt.rect.right() - text_left - 6, 1),
            opt.rect.height(),
        )

        plain = str(index.data(Qt.ItemDataRole.DisplayRole) or "")
        code = str(index.data(Qt.ItemDataRole.UserRole) or "")
        code_tail = code.split("/")[-1] if code else ""

        if needle:
            doc = QTextDocument()
            doc.setDefaultFont(opt.font)
            doc.setHtml(highlight_plain(plain, needle))
            doc.setTextWidth(max(text_rect.width(), 1))
            painter.save()
            painter.translate(text_rect.topLeft())
            doc.drawContents(painter)
            painter.restore()
        elif checked and code_tail and code_tail in plain:
            pos = plain.find(code_tail)
            before = plain[:pos]
            mid = plain[pos : pos + len(code_tail)]
            after = plain[pos + len(code_tail) :]
            x = text_rect.left()
            baseline = text_rect.y() + opt.fontMetrics.ascent()
            metrics = opt.fontMetrics
            if before:
                painter.setPen(opt.palette.color(QPalette.ColorRole.Text))
                painter.drawText(x, baseline, before)
                x += metrics.horizontalAdvance(before)
            painter.setPen(QColor(ACCENT))
            painter.drawText(x, baseline, mid)
            x += metrics.horizontalAdvance(mid)
            if after:
                painter.setPen(opt.palette.color(QPalette.ColorRole.Text))
                painter.drawText(x, baseline, after)
        else:
            painter.setPen(QColor(ACCENT) if checked else opt.palette.color(QPalette.ColorRole.Text))
            elided = opt.fontMetrics.elidedText(
                plain,
                Qt.TextElideMode.ElideRight,
                max(text_rect.width(), 1),
            )
            painter.drawText(
                text_rect,
                int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
                elided,
            )
