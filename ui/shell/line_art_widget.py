"""Decorative header line art (reference mockup SVG)."""

from __future__ import annotations

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtSvgWidgets import QSvgWidget
from PySide6.QtWidgets import QVBoxLayout, QWidget

from ui.resources import resource_path
from ui.theme.tokens import ACCENT, BORDER, SPACE_LINE_ART_HEIGHT, SPACE_LINE_ART_MIN_WIDTH


class LineArtWidget(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("LineArtWidget")
        h = int(SPACE_LINE_ART_HEIGHT)
        self.setMinimumHeight(h)
        self.setMaximumHeight(h)
        self.setMinimumWidth(int(SPACE_LINE_ART_MIN_WIDTH))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        svg_path = resource_path("art", "header-lines.svg")
        self._svg = QSvgWidget(str(svg_path), self)
        self._svg.setObjectName("LineArtSvg")
        self._use_fallback = not self._svg.renderer().isValid()
        if self._use_fallback:
            self._svg.hide()
        layout.addWidget(self._svg)

    def paintEvent(self, event) -> None:
        if not self._use_fallback:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        if w < 40:
            painter.end()
            return

        gray = QColor(BORDER)
        red = QColor(ACCENT)
        red.setAlpha(200)

        paths = [
            (gray, 1.0, LineArtWidget._wave_path(w, h, 0.55, 0.12, 3)),
            (gray, 0.8, LineArtWidget._wave_path(w, h, 0.48, 0.18, 5)),
            (red, 1.2, LineArtWidget._wave_path(w, h, 0.42, 0.08, 2)),
            (gray, 0.6, LineArtWidget._wave_path(w, h, 0.35, 0.22, 4)),
        ]
        for color, width, path in paths:
            pen = QPen(color, width)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(path)

        for x_ratio, y_ratio in ((0.72, 0.35), (0.85, 0.55), (0.62, 0.68)):
            cx = w * x_ratio
            cy = h * y_ratio
            painter.setBrush(red if x_ratio > 0.8 else gray)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(cx, cy), 3, 3)

        painter.end()

    @staticmethod
    def _wave_path(w: float, h: float, y_base: float, amp: float, phase: float) -> QPainterPath:
        path = QPainterPath()
        path.moveTo(w * 0.35, h * y_base)
        c1x, c1y = w * 0.55, h * (y_base - amp)
        c2x, c2y = w * 0.75, h * (y_base + amp * 0.6)
        endx, endy = w * 0.98, h * (y_base - amp * 0.3 + phase * 0.01)
        path.cubicTo(c1x, c1y, c2x, c2y, endx, endy)
        return path
