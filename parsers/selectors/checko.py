"""CSS/XPath selectors for checko.ru advanced search (Quasar UI)."""

ADVANCED_SEARCH_URL = "https://checko.ru/search/advanced"

# Readonly filter triggers (value substring identifies field)
ACTIVITY_INPUT_VALUE = "деятельност"
REGION_INPUT_VALUE = "регион"

# Modals
MODAL_SHOW = ".modal.show"
MODAL_BODY = ".modal.show .modal-body"
MODAL_CLOSE = ".modal.show .btn-close"
MODAL_DONE_BUTTON = "//div[contains(@class,'modal')]//button[contains(.,'Готово')]"
MODAL_SEARCH_INPUT = ".modal.show input[placeholder*='Быстрый']"
MODAL_CHECKBOX = ".modal.show .q-checkbox"
MODAL_CLICKABLE_ROW = ".modal.show .modal-body *"

# Form controls
Q_TOGGLE = ".q-toggle"
STATUS_TOGGLE_LABEL = "действующ"
REVENUE_TOGGLE_LABEL = "Выручка за"
APPLY_BUTTON_TEXT = "Применить"
OKVED_FILTER_INPUT = "input.q-field__native:not([readonly])"

# Results
COMPANY_LINK_CSS = "a[href*='/company/']"
COMPANY_LINK_SKIP = "/company/select"

# Company card page
COMPANY_NAME = "h1"
PHONE_LINK = "a[href^='tel:']"

# Timeouts (seconds)
WAIT_TIMEOUT = 25
MODAL_WAIT = 3

# Line patterns (modal body text lines)
import re

REGION_LINE = re.compile(r"^(\d{2})\s+(.+)$")
CATEGORY_LINE = re.compile(r"^([A-Z])\s+(.+)$")
FEDERAL_DISTRICT_SUFFIX = "федеральный округ"
