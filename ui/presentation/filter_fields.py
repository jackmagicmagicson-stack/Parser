"""Native-looking filter inputs (presentation only)."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QAbstractSpinBox, QComboBox, QDoubleSpinBox, QSpinBox


def configure_filter_combo(combo: QComboBox) -> None:
    combo.setObjectName("StyledField")
    combo.setMinimumHeight(32)


def configure_filter_spin(spin: QSpinBox | QDoubleSpinBox) -> None:
    spin.setObjectName("StyledField")
    spin.setFrame(False)
    spin.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.PlusMinus)
    spin.setMinimumHeight(32)
    spin.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
