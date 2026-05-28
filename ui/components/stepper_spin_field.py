"""Integer spin with explicit red stepper buttons (same chrome as RevenueField)."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QHBoxLayout,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)


class StepperSpinField(QWidget):
    """Integer spin without native chrome; red ▲▼ on the right."""

    valueChanged = Signal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("RevenueField")

        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)

        self._spin = QSpinBox()
        self._spin.setObjectName("RevenueSpinInput")
        self._spin.setFrame(False)
        self._spin.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        self._spin.setAlignment(
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft
        )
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

    def setRange(self, low: int, high: int) -> None:
        self._spin.setRange(low, high)

    def setValue(self, value: int) -> None:
        self._spin.setValue(value)

    def value(self) -> int:
        return self._spin.value()

    def blockSignals(self, block: bool) -> bool:
        blocked = super().blockSignals(block)
        self._spin.blockSignals(block)
        return blocked

    def setEnabled(self, enabled: bool) -> None:
        super().setEnabled(enabled)
        self._spin.setEnabled(enabled)
        self._btn_up.setEnabled(enabled)
        self._btn_down.setEnabled(enabled)

    def setFixedWidth(self, w: int) -> None:
        super().setFixedWidth(w)
        self._spin.setMinimumWidth(max(24, w - 28))

    def setFixedHeight(self, h: int) -> None:
        super().setFixedHeight(h)
        self._spin.setFixedHeight(h)
