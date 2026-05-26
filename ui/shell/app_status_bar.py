"""Custom status bar: readiness, DB cache count, clock."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QStatusBar, QWidget

from ui.resources import load_icon
from ui.theme.tokens import STATE_BUSY, STATE_ERROR, STATE_SUCCESS


class AppStatusBar(QStatusBar):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._build_widgets()
        self._clock = QTimer(self)
        self._clock.timeout.connect(self._tick_clock)
        self._clock.start(1000)
        self._tick_clock()
        self.set_ready("Готов к работе")

    def _build_widgets(self) -> None:
        host = QWidget()
        row = QHBoxLayout(host)
        row.setContentsMargins(8, 0, 8, 0)
        row.setSpacing(8)

        self._dot = QLabel()
        self._dot.setObjectName("StatusDot")
        self._dot.setFixedSize(8, 8)

        self._message = QLabel()
        self._message.setObjectName("StatusMessage")

        row.addWidget(self._dot)
        row.addWidget(self._message)
        row.addStretch(1)
        self.addWidget(host, 1)

        right = QWidget()
        right_row = QHBoxLayout(right)
        right_row.setContentsMargins(0, 0, 12, 0)
        right_row.setSpacing(10)

        self._db_label = QLabel("Записей в БД: 0")
        self._db_label.setObjectName("StatusDbCount")

        db_icon = QLabel()
        db_icon.setPixmap(load_icon("database.svg", size=14).pixmap(14, 14))
        db_icon.setFixedSize(16, 16)

        self._clock_label = QLabel()
        self._clock_label.setObjectName("StatusClock")
        self._clock_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        right_row.addWidget(self._db_label)
        right_row.addWidget(db_icon)
        right_row.addWidget(self._clock_label)
        self.addPermanentWidget(right)

    def set_ready(self, message: str = "Готов к работе") -> None:
        self._set_dot_color(STATE_SUCCESS)
        self._message.setText(message)

    def set_busy(self, message: str) -> None:
        self._set_dot_color(STATE_BUSY)
        self._message.setText(message)

    def set_error(self, message: str) -> None:
        self._set_dot_color(STATE_ERROR)
        self._message.setText(message)

    def set_message(self, message: str, *, busy: bool = False) -> None:
        if busy:
            self.set_busy(message)
        else:
            self.set_ready(message)

    def set_db_count(self, count: int) -> None:
        formatted = f"{count:,}".replace(",", "\u202f")
        self._db_label.setText(f"Записей в БД: {formatted}")

    def _set_dot_color(self, color: str) -> None:
        self._dot.setStyleSheet(
            f"background-color: {color}; border-radius: 4px; min-width: 8px; max-width: 8px;"
        )

    def _tick_clock(self) -> None:
        self._clock_label.setText(datetime.now().strftime("%H:%M"))
