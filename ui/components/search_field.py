"""Search input with leading icon (reference card header)."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QSizePolicy, QWidget

from ui.resources import load_icon
from ui.theme.tokens import TEXT_SUBTLE


class SearchField(QWidget):
    """Compact search row: icon + line edit."""

    textChanged = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("SearchField")
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )

        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)

        self._icon = QLabel()
        self._icon.setObjectName("SearchIcon")
        self._icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._icon.setFixedWidth(28)
        search_pm = load_icon("search.svg", size=14, color=TEXT_SUBTLE)
        if not search_pm.isNull():
            self._icon.setPixmap(search_pm.pixmap(14, 14))

        self.line_edit = QLineEdit()
        self.line_edit.setObjectName("CardSearchField")
        self.line_edit.setPlaceholderText("Поиск…")
        self.line_edit.textChanged.connect(self.textChanged.emit)

        row.addWidget(self._icon)
        row.addWidget(self.line_edit, stretch=1)

    def setPlaceholderText(self, text: str) -> None:
        self.line_edit.setPlaceholderText(text)

    def text(self) -> str:
        return self.line_edit.text()

    def setText(self, text: str) -> None:
        self.line_edit.setText(text)

    def clear(self) -> None:
        self.line_edit.clear()

    def setEnabled(self, enabled: bool) -> None:
        super().setEnabled(enabled)
        self.line_edit.setEnabled(enabled)
        self._icon.setEnabled(enabled)
