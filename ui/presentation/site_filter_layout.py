"""Three-card selection panel + action footer (presentation only)."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDoubleSpinBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ui.components.category_accordion import CategoryAccordion
from ui.components.filter_card import FilterCard
from ui.components.revenue_field import RevenueField
from ui.components.search_field import SearchField
from ui.presentation.filter_fields import configure_filter_combo, configure_filter_spin
from ui.theme.tokens import (
    SPACE_CARD_GAP,
    SPACE_CARD_MIN_WIDTH_CATEGORIES,
    SPACE_CARD_MIN_WIDTH_FILTERS,
    SPACE_CARD_FOOTER_GAP_CATEGORIES,
    SPACE_CARD_MIN_WIDTH_REGIONS,
    SPACE_FILTERS_FIELD_HEIGHT,
    SPACE_FILTERS_LABEL_GAP,
    SPACE_FILTERS_LABEL_HEIGHT,
    SPACE_FILTERS_REVENUE_SPIN_MIN,
    SPACE_FILTERS_SECTION_GAP,
    SPACE_FILTERS_SECTION_GAP_BLOCK,
    SPACE_FILTERS_SECTION_GAP_MAJOR,
    SPACE_SELECTION_ROW_HEIGHT_FILTERS,
    SPACE_FOOTER_ACTIONS_GAP,
    SPACE_FOOTER_STATUS_GAP,
    SPACE_FOOTER_TOP,
    SPACE_PANEL_TO_FOOTER,
    SPACE_SELECTION_ROW_HEIGHT,
    SPACE_ACTIONS_STRETCH_REFRESH,
    SPACE_ACTIONS_STRETCH_RUN,
    SPACE_STRETCH_CATEGORIES,
    SPACE_STRETCH_FILTERS,
    SPACE_STRETCH_REGIONS,
)


def _field_label(
    text: str,
    *,
    filters: bool = False,
    tone: str = "section",
) -> QLabel:
    label = QLabel(text)
    if filters:
        label.setObjectName("FieldLabelSection")
    else:
        label.setObjectName("FieldLabel")
    label.setSizePolicy(
        QSizePolicy.Policy.Preferred,
        QSizePolicy.Policy.Fixed,
    )
    if filters:
        label.setFixedHeight(int(SPACE_FILTERS_LABEL_HEIGHT))
    return label


def _add_filters_section_gap(
    card: FilterCard,
    *,
    kind: str = "default",
) -> None:
    gaps = {
        "default": int(SPACE_FILTERS_SECTION_GAP),
        "major": int(SPACE_FILTERS_SECTION_GAP_MAJOR),
        "block": int(SPACE_FILTERS_SECTION_GAP_BLOCK),
    }
    card.content_layout.addSpacing(gaps.get(kind, gaps["default"]))


def _prepare_filter_field(widget, *, height: int | None = None) -> None:
    h = height or int(SPACE_FILTERS_FIELD_HEIGHT)
    widget.setSizePolicy(
        QSizePolicy.Policy.Expanding,
        QSizePolicy.Policy.Fixed,
    )
    widget.setFixedHeight(h)
    if isinstance(widget, (QSpinBox, QDoubleSpinBox)):
        configure_filter_spin(widget)
    elif hasattr(widget, "addItems"):
        configure_filter_combo(widget)
    else:
        widget.setObjectName("StyledField")


def _prepare_revenue_field(widget: RevenueField) -> None:
    h = int(SPACE_FILTERS_FIELD_HEIGHT)
    widget.setSizePolicy(
        QSizePolicy.Policy.Expanding,
        QSizePolicy.Policy.Fixed,
    )
    widget.setFixedHeight(h)
    widget.setMinimumWidth(int(SPACE_FILTERS_REVENUE_SPIN_MIN))


def _configure_data_scroll(widget) -> None:
    """Calm vertical scroll inside data cards (no horizontal squeeze)."""
    widget.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    widget.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)


def _add_filter_group(
    card: FilterCard,
    label_text: str,
    control: QWidget,
) -> None:
    group = QVBoxLayout()
    group.setContentsMargins(0, 0, 0, 0)
    group.setSpacing(int(SPACE_FILTERS_LABEL_GAP))
    group.addWidget(_field_label(label_text, filters=True))
    group.addWidget(control)
    card.add_layout(group)


def build_site_filter_body(
    host: QWidget,
    *,
    category_accordion: CategoryAccordion,
    regions_list,
    category_search: QLineEdit | SearchField | None = None,
    categories_selected_label: QLabel | None = None,
    categories_reset_btn: QPushButton | None = None,
    regions_selected_label: QLabel | None = None,
    regions_reset_btn: QPushButton | None = None,
    status_combo,
    okved_edit,
    revenue_min_spin,
    revenue_max_spin,
    limit_spin,
    btn_refresh: QPushButton,
    btn_run: QPushButton,
    progress_bar: QProgressBar,
    status_label: QLabel,
) -> None:
    """Attach 3-card panel; widget instances must already exist."""
    if hasattr(regions_list, "setObjectName"):
        regions_list.setObjectName("StyledList")
    for w in (status_combo, okved_edit, limit_spin):
        _prepare_filter_field(w)
    _prepare_revenue_field(revenue_min_spin)
    _prepare_revenue_field(revenue_max_spin)
    if category_search is not None:
        if isinstance(category_search, SearchField):
            category_search.setMaximumWidth(200)
            category_search.setMinimumWidth(120)
        else:
            category_search.setObjectName("CardSearchField")
            category_search.setMaximumWidth(168)
            category_search.setMinimumWidth(96)

    row_h = int(SPACE_SELECTION_ROW_HEIGHT)
    data_grow = QSizePolicy(
        QSizePolicy.Policy.Expanding,
        QSizePolicy.Policy.Expanding,
    )

    root = QVBoxLayout(host)
    root.setContentsMargins(0, 0, 0, 0)
    root.setSpacing(0)

    cards_row = QHBoxLayout()
    cards_row.setSpacing(int(SPACE_CARD_GAP))
    cards_row.setAlignment(
        Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft
    )

    cat_selected = categories_selected_label or QLabel("Выбрано: —")
    cat_selected.setObjectName("CardSelectionStatus")
    cat_reset = categories_reset_btn or QPushButton("Сбросить")
    cat_reset.setObjectName("CardResetButton")
    cat_reset.setFlat(True)

    reg_selected = regions_selected_label or QLabel("Выбрано: —")
    reg_selected.setObjectName("CardSelectionStatus")
    reg_reset = regions_reset_btn or QPushButton("Сбросить")
    reg_reset.setObjectName("CardResetButton")
    reg_reset.setFlat(True)

    cat_card = FilterCard(
        "Категории (ОКВЭД)",
        role="categories",
        header_accessory=category_search,
    )
    cat_card.setFixedHeight(row_h)
    cat_card.setMinimumWidth(int(SPACE_CARD_MIN_WIDTH_CATEGORIES))
    category_accordion.setSizePolicy(data_grow)
    cat_card.add_content_widget(category_accordion, stretch=1)
    cat_card.add_footer_row(
        cat_selected,
        cat_reset,
        top_gap=int(SPACE_CARD_FOOTER_GAP_CATEGORIES),
    )
    cards_row.addWidget(cat_card, stretch=int(SPACE_STRETCH_CATEGORIES))

    reg_card = FilterCard("Регионы", role="regions")
    reg_card.setFixedHeight(row_h)
    reg_card.setMinimumWidth(int(SPACE_CARD_MIN_WIDTH_REGIONS))
    if hasattr(regions_list, "setVerticalScrollBarPolicy"):
        _configure_data_scroll(regions_list)
    regions_list.setSizePolicy(data_grow)
    reg_card.add_content_widget(regions_list, stretch=1)
    reg_card.add_footer_row(reg_selected, reg_reset)
    cards_row.addWidget(reg_card, stretch=int(SPACE_STRETCH_REGIONS))

    filt_row_h = int(SPACE_SELECTION_ROW_HEIGHT_FILTERS)
    filt_card = FilterCard("Фильтры", role="filters")
    filt_card.setFixedHeight(filt_row_h)
    filt_card.setMinimumWidth(int(SPACE_CARD_MIN_WIDTH_FILTERS))
    filt_card.content_layout.setSpacing(0)
    _add_filter_group(filt_card, "Статус", status_combo)
    _add_filters_section_gap(filt_card)
    _add_filter_group(filt_card, "ОКВЭД (фильтр)", okved_edit)
    _add_filters_section_gap(filt_card, kind="major")

    revenue_group = QVBoxLayout()
    revenue_group.setContentsMargins(0, 0, 0, 0)
    revenue_group.setSpacing(int(SPACE_FILTERS_LABEL_GAP))
    revenue_group.addWidget(_field_label("Выручка, млн руб.", filters=True))
    revenue_row = QHBoxLayout()
    revenue_row.setSpacing(8)
    revenue_row.addWidget(revenue_min_spin, stretch=1)
    dash = QLabel("—")
    dash.setObjectName("FieldLabelSection")
    dash.setFixedWidth(14)
    dash.setFixedHeight(int(SPACE_FILTERS_LABEL_HEIGHT))
    dash.setAlignment(Qt.AlignmentFlag.AlignCenter)
    revenue_row.addWidget(dash)
    revenue_row.addWidget(revenue_max_spin, stretch=1)
    revenue_group.addLayout(revenue_row)
    filt_card.add_layout(revenue_group)

    _add_filters_section_gap(filt_card, kind="block")
    _add_filter_group(filt_card, "Количество компаний", limit_spin)
    filt_card.content_layout.addStretch(1)
    cards_row.addWidget(filt_card, stretch=int(SPACE_STRETCH_FILTERS))

    root.addLayout(cards_row, stretch=0)
    root.addSpacing(int(SPACE_PANEL_TO_FOOTER))

    footer_host = QWidget()
    footer_host.setObjectName("ActionFooter")
    footer = QVBoxLayout(footer_host)
    footer.setContentsMargins(0, int(SPACE_FOOTER_TOP), 0, 0)
    footer.setSpacing(int(SPACE_FOOTER_ACTIONS_GAP))

    actions = QHBoxLayout()
    actions.setSpacing(12)
    btn_refresh.setObjectName("SecondaryButton")
    btn_run.setObjectName("PrimaryButton")
    btn_refresh.setText("↻  Обновить категории")
    btn_run.setText("Запустить задачу  →")
    btn_refresh.setMinimumHeight(44)
    btn_run.setMinimumHeight(44)
    actions.addWidget(btn_refresh, stretch=int(SPACE_ACTIONS_STRETCH_REFRESH))
    actions.addWidget(btn_run, stretch=int(SPACE_ACTIONS_STRETCH_RUN))
    footer.addLayout(actions)

    progress_bar.setObjectName("TabProgress")
    footer.addWidget(progress_bar)

    footer.addSpacing(int(SPACE_FOOTER_STATUS_GAP))
    status_label.setObjectName("TabStatus")
    footer.addWidget(status_label)

    root.addWidget(footer_host)
    root.addStretch(1)


def build_site_filter_layout(
    host: QWidget,
    **kwargs,
) -> None:
    """Alias for build_site_filter_body (used by CheckoTab)."""
    build_site_filter_body(host, **kwargs)
