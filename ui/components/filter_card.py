"""Card container for selection panel sections (presentation only)."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ui.theme.tokens import (
    SPACE_CARD_FOOTER_GAP,
    SPACE_CARD_INNER,
    SPACE_CARD_INNER_DATA,
    SPACE_CARD_PAD,
    SPACE_CARD_PAD_DATA,
    SPACE_CARD_PAD_DATA_TOP,
    SPACE_CARD_PAD_FILTERS,
)


class FilterCard(QFrame):
    """Card with title, optional header search, content, optional footer row."""

    _ROLE_NAMES = {
        "categories": "FilterCardCategories",
        "regions": "FilterCardRegions",
        "filters": "FilterCardFilters",
    }

    def __init__(
        self,
        title: str,
        *,
        role: str = "",
        show_title: bool = True,
        header_accessory: QWidget | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName(self._ROLE_NAMES.get(role, "FilterCard"))

        if role in self._ROLE_NAMES:
            shadow = QGraphicsDropShadowEffect(self)
            shadow.setBlurRadius(12)
            shadow.setOffset(0, 2)
            shadow.setColor(QColor(0, 0, 0, 28))
            self.setGraphicsEffect(shadow)

        is_data = role in ("categories", "regions")
        root = QVBoxLayout(self)
        if is_data:
            side = int(SPACE_CARD_PAD_DATA)
            top = int(SPACE_CARD_PAD_DATA_TOP)
            root.setContentsMargins(side, top, side, side)
            root.setSpacing(int(SPACE_CARD_INNER_DATA))
            self.setSizePolicy(
                QSizePolicy.Policy.Preferred,
                QSizePolicy.Policy.Expanding,
            )
        else:
            pad = int(SPACE_CARD_PAD_FILTERS)
            root.setContentsMargins(pad, pad, pad, pad)
            root.setSpacing(8)
            self.setSizePolicy(
                QSizePolicy.Policy.Preferred,
                QSizePolicy.Policy.Minimum,
            )

        self._title_label = QLabel(title)
        self._title_label.setObjectName("CardTitle")
        self._title_label.setSizePolicy(
            QSizePolicy.Policy.Preferred,
            QSizePolicy.Policy.Fixed,
        )

        if show_title and title:
            if header_accessory is not None:
                header_row = QHBoxLayout()
                header_row.setContentsMargins(0, 0, 0, 0)
                header_row.setSpacing(10)
                header_row.addWidget(self._title_label)
                header_row.addStretch(1)
                header_accessory.setSizePolicy(
                    QSizePolicy.Policy.Expanding,
                    QSizePolicy.Policy.Fixed,
                )
                header_row.addWidget(header_accessory, stretch=1)
                root.addLayout(header_row)
            else:
                root.addWidget(self._title_label)
        elif header_accessory is not None:
            root.addWidget(header_accessory)

        self.content_layout = QVBoxLayout()
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        gap = int(SPACE_CARD_INNER_DATA if is_data else SPACE_CARD_INNER)
        self.content_layout.setSpacing(gap)
        root.addLayout(self.content_layout, stretch=1 if is_data else 0)

        self.body_layout = self.content_layout

    def add_content_widget(self, widget: QWidget, *, stretch: int = 0) -> None:
        self.content_layout.addWidget(widget, stretch)

    def add_content_layout(self, layout) -> None:
        self.content_layout.addLayout(layout)

    def add_widget(self, widget: QWidget, *, stretch: int = 0) -> None:
        self.add_content_widget(widget, stretch=stretch)

    def add_layout(self, layout) -> None:
        self.add_content_layout(layout)

    def add_footer_row(
        self,
        left: QWidget,
        right: QWidget,
        *,
        top_gap: int | None = None,
    ) -> None:
        gap = top_gap if top_gap is not None else int(SPACE_CARD_FOOTER_GAP)
        self.content_layout.addSpacing(gap)
        footer = QHBoxLayout()
        footer.setContentsMargins(0, 0, 0, 0)
        footer.setSpacing(8)
        left.setMinimumHeight(20)
        right.setMinimumHeight(20)
        align_vc = Qt.AlignmentFlag.AlignVCenter
        footer.addWidget(left, stretch=1, alignment=align_vc | Qt.AlignmentFlag.AlignLeft)
        footer.addWidget(right, alignment=align_vc | Qt.AlignmentFlag.AlignRight)
        self.content_layout.addLayout(footer)
