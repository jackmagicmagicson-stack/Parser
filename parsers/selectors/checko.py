"""CSS/XPath selectors for checko.ru advanced search (Quasar + Bootstrap)."""

from __future__ import annotations

import re

ADVANCED_SEARCH_URL = "https://checko.ru/search/advanced"

# Filter triggers (readonly Quasar fields)
ACTIVITY_INPUT_VALUE = "деятельност"
REGION_INPUT_VALUE = "регион"

# Activity / region modals (q-tree)
ACTIVITY_SELECT_BUTTON = "#activity_select_button"
ACTIVITY_SELECT_INPUT = "#activity_select_button input.q-field__native"
LOCATION_SELECT_BUTTON = "#location_select_button"
LOCATION_SELECT_INPUT = "#location_select_button input.q-field__native"
REGION_SELECT_INPUT = (
    "#location_select_button input.q-field__native, "
    "#region_select_button input.q-field__native, "
    "#regions_select_button input.q-field__native"
)
LOCATION_MODAL = "#location_tree_modal"
LOCATION_MODAL_SHOW = "#location_tree_modal.modal.show"
LOCATION_MODAL_SEARCH = (
    "#location_tree_modal #vue_location input[placeholder*='Быстрый'], "
    "#location_tree_modal input[placeholder*='Быстрый']"
)
LOCATION_MODAL_DONE = (
    "#location_tree_modal button.bg-primary, "
    "#location_tree_modal #vue_location button.q-btn"
)
FINANCIAL_COLLAPSE = "#flush-collapse-5"
FINANCIAL_TOGGLE = "#flush-collapse-5 .accordion-body div.mb-2 .q-toggle"
FINANCIAL_REVENUE_INPUTS = (
    "#flush-collapse-5 .accordion-body div.mb-4 input.q-field__native"
)
LOCATION_TREE = (
    "#location_tree_modal #vue_location .location-tree, "
    "#location_tree_modal .location-tree, #vue_location .location-tree"
)
ACTIVITY_MODAL = "#activity_tree_modal"
ACTIVITY_MODAL_SHOW = "#activity_tree_modal.modal.show"
ACTIVITY_TREE = (
    "#activity_tree_modal #vue_activity .activity-tree, "
    "#activity_tree_modal .activity-tree, #vue_activity .activity-tree"
)
ACTIVITY_TREE_NODE_PARENT = ".q-tree__node--parent"
ACTIVITY_TREE_ARROW = ":scope > .q-tree__node-header .q-tree__arrow"
ACTIVITY_TREE_CHILDREN = ":scope > .q-tree__children, :scope > .q-tree__node-collapsible > .q-tree__children"

MAX_ACTIVITY_EXPAND_CLICKS = 800
MAX_ACTIVITY_NODES = 2000
REGION_MODAL = "#location_tree_modal, #region_tree_modal, #regions_tree_modal"
REGION_TREE = (
    "#location_tree_modal #vue_location .location-tree, "
    "#location_tree_modal .location-tree, "
    "#region_tree_modal .q-tree, #regions_tree_modal .q-tree, "
    "#vue_region .q-tree, #vue_regions .q-tree, #vue_location .location-tree"
)
FINANCIAL_ACCORDION = "#select-accordion .accordion-item"
FINANCIAL_ACCORDION_BUTTON = (
    "#select-accordion .accordion-button"
)
FINANCIAL_ACCORDION_BODY = (
    "#select-accordion .accordion-collapse.show .accordion-body, "
    "#flush-collapse-5 .accordion-body"
)
APPLY_BUTTON_SCOPE = "#lsc #vue button.q-btn"

MODAL_SHOW = ".modal.show"
MODAL_BODY = ".modal.show .modal-body"
MODAL_CLOSE = ".modal.show .btn-close"
MODAL_DONE_BUTTON = "//div[contains(@class,'modal')]//button[contains(.,'Готово')]"
MODAL_SEARCH_INPUT = ".modal.show input[placeholder*='Быстрый']"

Q_TREE_NODE = ".q-tree__node"
Q_TREE_NODE_PARENT = ".q-tree__node--parent"
Q_TREE_HEADER = ".q-tree__node-header"
Q_TREE_ARROW = ".q-tree__arrow"
Q_TREE_CHILDREN = ".q-tree__children"
Q_CHECKBOX = ".q-checkbox"

# Main filter form (desktop sidebar or inline blocks on select-page)
PAGE_MAIN = "main.select-page, main"
FILTER_READONLY_INPUT = "input.q-field__native[readonly]"
SELECT_ACCORDION = "#select-accordion"
ACCORDION_ITEM = "#select-accordion .accordion-item, main .accordion-item"
ACCORDION_BUTTON = ".accordion-button"
Q_TOGGLE = ".q-toggle"

SECTION_ACTIVITY_KEYWORDS = ("вид", "деятельност", "оквэд")
SECTION_REGION_KEYWORDS = ("регион",)
SECTION_FINANCIAL_KEYWORDS = ("финансов", "отчётност", "отчетност", "выручк")
SIDEBAR_EXPAND_SLEEP = 0.5

# Form controls
STATUS_TOGGLE_LABEL = "действующ"
APPLY_BUTTON_TEXT = "Применить"
OKVED_FILTER_INPUT = "input.q-field__native:not([readonly])"
REVENUE_INPUT_SELECTOR = "input.q-field__native:not([readonly])"

# Results (after «Применить» on /select)
RESULTS_SECTION = "#top .select-section"
RESULTS_COUNT = (
    "#top .select-section div.text-secondary.mb-2, "
    "#top div.text-secondary.mb-2"
)
RESULTS_PAGINATION = (
    "#top .select-section ul.pagination, "
    "#top ul.pagination, "
    "ul.pagination.justify-content-center"
)
RESULTS_PAGE_SIZE = 25

COMPANY_LINK_CSS = "a[href*='/company/']"
COMPANY_LINK_SKIP = "/company/select"
RESULTS_RANGE_RE = re.compile(
    r"с\s+(\d+)\s+по\s+(\d+)\s+из\s+(\d+)",
    re.IGNORECASE | re.UNICODE,
)

# Company card page
COMPANY_NAME = "#cn"
COMPANY_ADDRESS_SELECTORS = (
    "#copy-x-address",
    "section#contacts #copy-x-address",
    "section#contacts span.copy",
)
CONTACTS_SECTION = "section#contacts"
PHONE_LINK = "a[href^='tel:']"
ACTIVITY_SECTION_LABEL = "Вид деятельности"
DIRECTOR_KEYWORDS = ("генеральный директор", "директор", "руководитель", "председатель")
FOUNDERS_LABEL = "Учредители"
LEADER_FIO_RE = re.compile(
    r"(?:(?:генеральный\s+)?директор|учредител[ья]?|руководител[ья]?|председател[ья]?)"
    r"[^А-ЯЁ]*"
    r"([А-ЯЁ][а-яё]+\s+[А-ЯЁ][а-яё]+\s+[А-ЯЁ][а-яё]+)"
    r"(?:\s+ИНН|\s+с\s+\d|\s*$)",
    re.IGNORECASE | re.UNICODE,
)
FIO_BEFORE_INN_RE = re.compile(
    r"([А-ЯЁ][а-яё]+\s+[А-ЯЁ][а-яё]+\s+[А-ЯЁ][а-яё]+)(?:\s+ИНН|\s+с\s+\d)",
    re.UNICODE,
)

# Timeouts (seconds)
WAIT_TIMEOUT = 25
MODAL_WAIT = 3
TREE_EXPAND_SLEEP = 0.35
CHECKBOX_CLICK_SLEEP = 0.25

MAX_CATEGORY_DEPTH = 3

# Line patterns
REGION_LINE = re.compile(r"^(\d{2})\s+(.+)$")
CATEGORY_TOP_LINE = re.compile(r"^([A-ZА-Я])\s+(.+)$", re.UNICODE)
OKVED_CODE_IN_TEXT = re.compile(r"\b(\d{2}(?:\.\d{1,2}){0,2})\b")
FEDERAL_DISTRICT_SUFFIX = "федеральный округ"

FIO_RE = re.compile(
    r"([А-ЯЁ][а-яё]+(?:\s+[А-ЯЁ][а-яё]+){1,3})"
)
