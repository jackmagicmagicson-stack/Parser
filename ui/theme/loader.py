"""Apply global Qt stylesheet from design tokens."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import QApplication

from ui.theme import tokens as t

_QSS_PATH = Path(__file__).resolve().parent / "app.qss"
_CHECKMARK_ICON = (
    Path(__file__).resolve().parent.parent.parent / "resources/icons/checkmark.svg"
)

_TOKEN_MAP = {
    "SHELL_BG": t.SHELL_BG,
    "SURFACE_BG": t.SURFACE_BG,
    "CARD_BG": t.CARD_BG,
    "ACCENT": t.ACCENT,
    "ACCENT_DEEP": t.ACCENT_DEEP,
    "ACCENT_DEEP_HOVER": t.ACCENT_DEEP_HOVER,
    "ACCENT_DEEP_PRESSED": t.ACCENT_DEEP_PRESSED,
    "BORDER": t.BORDER,
    "BORDER_STRONG": t.BORDER_STRONG,
    "BORDER_INPUT": t.BORDER_INPUT,
    "BORDER_FOCUS": t.BORDER_FOCUS,
    "TEXT_PRIMARY": t.TEXT_PRIMARY,
    "TEXT_SECONDARY": t.TEXT_SECONDARY,
    "TEXT_MUTED": t.TEXT_MUTED,
    "TEXT_SUBTLE": t.TEXT_SUBTLE,
    "TEXT_ON_ACCENT": t.TEXT_ON_ACCENT,
    "SURFACE_DATA": t.SURFACE_DATA,
    "SURFACE_INSET": t.SURFACE_INSET,
    "SURFACE_HOVER": t.SURFACE_HOVER,
    "SURFACE_SELECTED": t.SURFACE_SELECTED,
    "SURFACE_SPIN_BTN": t.SURFACE_SPIN_BTN,
    "STATE_SUCCESS": t.STATE_SUCCESS,
    "STATE_ERROR": t.STATE_ERROR,
    "SHELL_TEXT": t.SHELL_TEXT,
    "SHELL_TEXT_MUTED": t.SHELL_TEXT_MUTED,
    "SHELL_BORDER": t.SHELL_BORDER,
    "RADIUS_MD": t.RADIUS_MD,
    "FONT_UI": t.FONT_UI,
    "FONT_DISPLAY": t.FONT_DISPLAY,
    "FONT_SIZE_APP_TITLE": t.FONT_SIZE_APP_TITLE,
    "CHECKMARK_ICON": _CHECKMARK_ICON.as_posix(),
}


def _load_qss_template() -> str:
    raw = _QSS_PATH.read_text(encoding="utf-8")
    for key, value in _TOKEN_MAP.items():
        raw = raw.replace(f"%{key}%", value)
    return raw


def apply_app_theme(app: QApplication) -> None:
    app.setStyleSheet(_load_qss_template())
    font = app.font()
    font.setPointSize(13)
    app.setFont(font)
