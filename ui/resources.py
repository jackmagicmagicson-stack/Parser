"""Static assets (icons, art) resolved from project root."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QSize
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESOURCES_DIR = _PROJECT_ROOT / "resources"
ICONS_DIR = RESOURCES_DIR / "icons"


def resource_path(*parts: str) -> Path:
    return RESOURCES_DIR.joinpath(*parts)


def icon_path(name: str) -> Path:
    return ICONS_DIR / name


def load_icon(name: str, size: int = 18, color: str | None = None) -> QIcon:
    """Load SVG icon; optional recolor via tint."""
    path = icon_path(name)
    if not path.is_file():
        return QIcon()
    renderer = QSvgRenderer(str(path))
    if not renderer.isValid():
        return QIcon()
    pixmap = QPixmap(QSize(size, size))
    pixmap.fill(QColor(0, 0, 0, 0))
    painter = QPainter(pixmap)
    renderer.render(painter)
    painter.end()
    if color:
        tinted = QPixmap(pixmap.size())
        tinted.fill(QColor(0, 0, 0, 0))
        p2 = QPainter(tinted)
        p2.drawPixmap(0, 0, pixmap)
        p2.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
        p2.fillRect(tinted.rect(), QColor(color))
        p2.end()
        pixmap = tinted
    return QIcon(pixmap)
