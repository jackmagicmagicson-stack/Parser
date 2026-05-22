"""CSS/XPath selectors for checko.ru advanced search (Quasar + Bootstrap)."""

from __future__ import annotations

import re

ADVANCED_SEARCH_URL = "https://checko.ru/search/advanced"

# Sidebar filter panel (select-page)
SELECT_ACCORDION = "#select-accordion"
ACCORDION_ITEM = "#select-accordion .accordion-item"
ACCORDION_BUTTON = ".accordion-button"
ACCORDION_BODY = ".accordion-collapse.show .accordion-body, .accordion-body.show"
Q_CHECKBOX = ".q-checkbox"
Q_TOGGLE = ".q-toggle"

SECTION_ACTIVITY_KEYWORDS = ("вид", "деятельност", "оквэд")
SECTION_REGION_KEYWORDS = ("регион",)
SECTION_FINANCIAL_KEYWORDS = ("финансов", "отчётност", "отчетност")

# Legacy modal (fallback)
ACTIVITY_INPUT_VALUE = "деятельност"
REGION_INPUT_VALUE = "регион"
MODAL_SHOW = ".modal.show"
MODAL_BODY = ".modal.show .modal-body"
MODAL_CLOSE = ".modal.show .btn-close"
MODAL_DONE_BUTTON = "//div[contains(@class,'modal')]//button[contains(.,'Готово')]"
MODAL_SEARCH_INPUT = ".modal.show input[placeholder*='Быстрый']"

# Form controls
STATUS_TOGGLE_LABEL = "действующ"
APPLY_BUTTON_TEXT = "Применить"
OKVED_FILTER_INPUT = "input.q-field__native:not([readonly])"
REVENUE_INPUT_SELECTOR = "input.q-field__native:not([readonly])"

# Results
COMPANY_LINK_CSS = "a[href*='/company/']"
COMPANY_LINK_SKIP = "/company/select"

# Company card page
COMPANY_NAME = "#cn"
PHONE_LINK = "a[href^='tel:']"
ACTIVITY_SECTION_LABEL = "Вид деятельности"
DIRECTOR_KEYWORDS = ("генеральный директор", "директор", "руководитель", "председатель")
FOUNDERS_LABEL = "Учредители"

# Timeouts (seconds)
WAIT_TIMEOUT = 25
MODAL_WAIT = 3
SIDEBAR_EXPAND_SLEEP = 0.5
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
