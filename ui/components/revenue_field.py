"""Revenue input with explicit red stepper buttons (macOS-safe)."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QDoubleSpinBox,
    QHBoxLayout,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class RevenueField(QWidget):
    """Double spin without native chrome; red ▲▼ on the right."""

    valueChanged = Signal(float)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("RevenueField")

        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)

        self._spin = QDoubleSpinBox()
        self._spin.setObjectName("RevenueSpinInput")
        self._spin.setFrame(False)
        self._spin.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        self._spin.setAlignment(
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft
        )
        self._spin.setGroupSeparatorShown(False)
        self._spin.valueChanged.connect(self.valueChanged.emit)

        step_col = QVBoxLayout()
        step_col.setContentsMargins(0, 0, 0, 0)
        step_col.setSpacing(0)

        self._btn_up = QPushButton("▲")
        self._btn_up.setObjectName("RevenueStepUp")
        self._btn_up.setFlat(True)
        self._btn_up.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_up.clicked.connect(self._spin.stepUp)

        self._btn_down = QPushButton("▼")
        self._btn_down.setObjectName("RevenueStepDown")
        self._btn_down.setFlat(True)
        self._btn_down.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_down.clicked.connect(self._spin.stepDown)

        step_col.addWidget(self._btn_up, stretch=1)
        step_col.addWidget(self._btn_down, stretch=1)

        step_host = QWidget()
        step_host.setObjectName("RevenueStepColumn")
        step_host.setLayout(step_col)
        step_host.setFixedWidth(28)

        row.addWidget(self._spin, stretch=1)
        row.addWidget(step_host)

    def setRange(self, low: float, high: float) -> None:
        self._spin.setRange(low, high)

    def setDecimals(self, n: int) -> None:
        self._spin.setDecimals(n)

    def setValue(self, value: float) -> None:
        self._spin.setValue(value)

    def value(self) -> float:
        return self._spin.value()

    def setEnabled(self, enabled: bool) -> None:
        super().setEnabled(enabled)
        self._spin.setEnabled(enabled)
        self._btn_up.setEnabled(enabled)
        self._btn_down.setEnabled(enabled)

    def setMinimumWidth(self, w: int) -> None:
        super().setMinimumWidth(w)
        self._spin.setMinimumWidth(max(60, w - 28))

    def setFixedHeight(self, h: int) -> None:
        super().setFixedHeight(h)
        self._spin.setFixedHeight(h)
