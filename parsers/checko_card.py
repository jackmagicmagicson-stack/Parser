"""Extract company card fields from checko.ru company page DOM/text."""

from __future__ import annotations

import re

from parsers.category_paths import path_matches_selection
from parsers.company_text import extract_okved, normalize_phones
from parsers.selectors import checko as sel

_SKIP_WORDS = frozenset(
    {
        "инн",
        "огрн",
        "кпп",
        "огрнип",
        "с ",
        "г.",
        "является",
    }
)


def parse_company_name(driver) -> str:
    from selenium.webdriver.common.by import By

    for css in (sel.COMPANY_NAME, "h1"):
        els = driver.find_elements(By.CSS_SELECTOR, css)
        if els and (els[0].text or "").strip():
            return els[0].text.strip()
    return (driver.title or "").split("—")[0].strip()


def parse_phones(driver) -> list[str]:
    from selenium.webdriver.common.by import By

    raw = [
        (el.text or "").strip() or (el.get_attribute("href") or "").replace("tel:", "")
        for el in driver.find_elements(By.CSS_SELECTOR, sel.PHONE_LINK)
    ]
    return normalize_phones(raw)


def parse_activities(body_text: str, selected_paths: list[str]) -> str:
    """Return comma-separated activity lines matching task selection."""
    lines = _extract_activity_lines(body_text)
    matched = [ln for ln in lines if path_matches_selection(ln, selected_paths)]
    if not matched and lines and not selected_paths:
        return ", ".join(lines[:3])
    return ", ".join(matched)


def _extract_activity_lines(body_text: str) -> list[str]:
    lines: list[str] = []
    capture = False
    for raw in body_text.split("\n"):
        line = raw.strip()
        if not line:
            if capture and lines:
                break
            continue
        low = line.lower()
        if sel.ACTIVITY_SECTION_LABEL.lower() in low:
            capture = True
            continue
        if capture:
            if any(
                stop in low
                for stop in (
                    "руковод",
                    "учредител",
                    "контакт",
                    "адрес",
                    "реквизит",
                    "налог",
                )
            ):
                break
            if len(line) > 2 and not line.startswith("ОКВЭД"):
                lines.append(line)
    return lines


def parse_leaders(body_text: str) -> list[str]:
    leaders: list[str] = []
    for block in _split_leader_blocks(body_text):
        for name in _names_from_block(block):
            if name and name not in leaders:
                leaders.append(name)
    return leaders


def _split_leader_blocks(text: str) -> list[str]:
    blocks: list[str] = []
    current: list[str] = []
    in_director = False
    in_founders = False

    for raw in text.split("\n"):
        line = raw.strip()
        if not line:
            continue
        low = line.lower()
        if sel.FOUNDERS_LABEL.lower() in low:
            if current and (in_director or in_founders):
                blocks.append("\n".join(current))
            current = [line]
            in_director = False
            in_founders = True
            continue
        if any(kw in low for kw in sel.DIRECTOR_KEYWORDS):
            if current and (in_director or in_founders):
                blocks.append("\n".join(current))
            current = [line]
            in_director = True
            in_founders = False
            continue
        if in_director or in_founders:
            current.append(line)

    if current and (in_director or in_founders):
        blocks.append("\n".join(current))
    return blocks


def _names_from_block(block: str) -> list[str]:
    names: list[str] = []
    for line in block.split("\n"):
        line = line.strip()
        if not line or sel.FOUNDERS_LABEL.lower() in line.lower():
            continue
        for m in sel.FIO_RE.finditer(line):
            name = m.group(1).strip()
            if _is_valid_person_name(name):
                names.append(name)
    return names


def _is_valid_person_name(name: str) -> bool:
    parts = name.split()
    if len(parts) < 2 or len(parts) > 4:
        return False
    low = name.lower()
    if any(w in low for w in _SKIP_WORDS):
        return False
    if re.search(r"\d", name):
        return False
    return True
