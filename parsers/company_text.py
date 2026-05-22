"""Shared text extraction helpers for company card pages."""

from __future__ import annotations

import re

REVENUE_RUBLES_PER_MLN = 1_000_000

OKVED_CODE_RE = re.compile(r"\b\d{2}\.\d{1,2}(?:\.\d{1,2})?\b")
LEADER_RE = re.compile(
    r"(?:Генеральный директор|директор|руководитель)[^\n]{0,40}?"
    r"([А-ЯЁ][а-яё]+(?:\s+[А-ЯЁ][а-яё]+){2,3})",
    re.IGNORECASE,
)


def normalize_phones(raw: str | list[str]) -> list[str]:
    if isinstance(raw, str):
        raw = [p.strip() for p in raw.replace(";", ",").split(",") if p.strip()]
    return [p for p in raw if p]


def extract_okved(body: str, *, skip_postal_like: bool = True) -> str:
    for code in OKVED_CODE_RE.findall(body):
        if len(code) > 8:
            continue
        if skip_postal_like and code.startswith("77"):
            continue
        return code
    return ""


def extract_category(body: str) -> str:
    cat_m = re.search(r'ОКВЭД[^"]*"([^"]+)"', body)
    if cat_m:
        return cat_m.group(1).strip()
    if "ОКВЭД" not in body:
        return ""
    snip = re.search(r"ОКВЭД[^\n]{0,120}", body)
    if not snip:
        return ""
    return snip.group(0).replace("ОКВЭД", "").strip(" :-")


def extract_leaders(body: str, *, strict: bool = True) -> list[str]:
    leaders: list[str] = []
    for m in LEADER_RE.finditer(body):
        name_part = m.group(1).strip()
        if not name_part or name_part in leaders:
            continue
        if strict:
            if len(name_part.split()) < 2:
                continue
            if "является" in name_part.lower():
                continue
        leaders.append(name_part)
    return leaders
