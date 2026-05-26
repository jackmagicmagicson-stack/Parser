"""Checklist row: checkbox + elided text with optional search highlight."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QModelIndex, QSize, Qt
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPalette, QTextDocument
from PySide6.QtWidgets import QApplication, QStyle, QStyledItemDelegate, QStyleOptionViewItem

from ui.presentation.text_highlight import highlight_plain
from ui.theme.tokens import ACCENT, SURFACE_HOVER, SURFACE_SELECTED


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
        opt.features |= QStyleOptionViewItem.ViewItemFeature.HasCheckIndicator

        widget = opt.widget
        needle = ""
        if widget is not None:
            needle = str(widget.property("filter_needle") or "")

        checked = index.data(Qt.ItemDataRole.CheckStateRole) == Qt.CheckState.Checked
        if checked:
            painter.fillRect(opt.rect, QColor(SURFACE_SELECTED))
        elif opt.state & QStyle.StateFlag.State_MouseOver:
            painter.fillRect(opt.rect, QColor(SURFACE_HOVER))

        style = widget.style() if widget else QApplication.style()
        check_opt = QStyleOptionViewItem(opt)
        check_rect = style.subElementRect(
            QStyle.SubElement.SE_ItemViewItemCheckIndicator,
            check_opt,
            widget,
        )
        if check_rect.isValid():
            style.drawPrimitive(
                QStyle.PrimitiveElement.PE_IndicatorItemViewItemCheck,
                check_opt,
                painter,
                widget,
            )

        text_rect = style.subElementRect(
            QStyle.SubElement.SE_ItemViewItemText,
            opt,
            widget,
        )
        if not text_rect.isValid():
            text_rect = opt.rect.adjusted(28, 0, -8, 0)
        else:
            text_rect = text_rect.adjusted(4, 0, -6, 0)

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
