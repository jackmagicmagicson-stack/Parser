"""Phone normalization for Bitrix24 CSV export."""

from __future__ import annotations

import re


def clean_phone(phone: str) -> str:
    """Keep digits and leading +; normalize 8… and 7… to +7…"""
    if not phone:
        return ""
    phone = re.sub(r"[^\d+]", "", phone)
    if phone.startswith("8"):
        phone = "+7" + phone[1:]
    if phone.startswith("7") and not phone.startswith("+"):
        phone = "+" + phone
    return phone


def is_valid_phone(phone: str) -> bool:
    """RU numbers (7/8): exactly 11 digits; others: at least 10 digits."""
    if not phone:
        return False
    digits = re.sub(r"\D", "", phone)
    if not digits:
        return False
    if digits[0] in ("7", "8"):
        return len(digits) == 11
    return len(digits) >= 10
