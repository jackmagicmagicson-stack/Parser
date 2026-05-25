"""Extract company card fields from checko.ru company page DOM/text."""

from __future__ import annotations

import re

from parsers.company_text import normalize_phones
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
        "директор",
        "учредитель",
        "учредители",
    }
)

_PHONE_TEXT_RE = re.compile(r"\+7[\d\s\-–()]+")

_JS_PARSE_LEADERS = """
const out = [];
const root = document.querySelector('article#top') || document.querySelector('main');
if (!root) return out;
function fioFrom(text) {
    const t = (text || '').replace(/\\s+/g, ' ').trim();
    const m = t.match(
        /(?:(?:генеральный\\s+)?директор|учредител[ья]?|руководител[ья]?|председател[ья]?)[^А-ЯЁ]*([А-ЯЁ][а-яё]+\\s+[А-ЯЁ][а-яё]+\\s+[А-ЯЁ][а-яё]+)(?:\\s+ИНН|\\s+с\\s+\\d|$)/iu
    );
    if (m) return m[1].trim();
    const m2 = t.match(/([А-ЯЁ][а-яё]+\\s+[А-ЯЁ][а-яё]+\\s+[А-ЯЁ][а-яё]+)(?:\\s+ИНН|\\s+с\\s+\\d)/u);
    return m2 ? m2[1].trim() : '';
}
const seen = new Set();
for (const el of root.querySelectorAll('.mb-3, .flex-grow-1.ms-3')) {
    const text = (el.innerText || '').replace(/\\s+/g, ' ').trim();
    if (!text) continue;
    const low = text.toLowerCase();
    if (
        low.includes('директор') ||
        low.includes('учредител') ||
        low.includes('руководител') ||
        low.includes('председател')
    ) {
        const name = fioFrom(text);
        if (name && !seen.has(name)) {
            seen.add(name);
            out.push(name);
        }
    }
}
return out;
"""

_JS_PARSE_PHONES = """
const phones = [];
const seen = new Set();
function add(p) {
    const v = (p || '').replace(/\\s+/g, ' ').trim();
    if (!v || seen.has(v)) return;
    seen.add(v);
    phones.push(v);
}
const contacts = document.querySelector('section#contacts');
if (contacts) {
    contacts.querySelectorAll('a[href^="tel:"]').forEach(a => {
        add((a.getAttribute('href') || '').replace(/^tel:/i, '') || (a.innerText || ''));
    });
    for (const col of contacts.querySelectorAll('.col-12.col-lg-4, .col-lg-4')) {
        const t = (col.innerText || '').replace(/\\s+/g, ' ').trim();
        if (!/телефон/i.test(t)) continue;
        const m = t.match(/\\+7[\\d\\s\\-–()]+/);
        if (m) add(m[0]);
        else {
            const rest = t.replace(/^телефон\\s*/i, '').trim();
            if (rest) add(rest);
        }
    }
}
document.querySelectorAll('a[href^="tel:"]').forEach(a => {
    add((a.getAttribute('href') || '').replace(/^tel:/i, '') || (a.innerText || ''));
});
return phones;
"""


def normalize_company_name(name: str) -> str:
    return re.sub(r"\s+", " ", name).strip()


def parse_company_name(driver) -> str:
    from selenium.webdriver.common.by import By

    for css in (sel.COMPANY_NAME, "h1#cn", "h1"):
        els = driver.find_elements(By.CSS_SELECTOR, css)
        if els and (els[0].text or "").strip():
            return normalize_company_name(els[0].text)
    return normalize_company_name((driver.title or "").split("—")[0])


def parse_address(driver) -> str:
    from selenium.webdriver.common.by import By

    for css in sel.COMPANY_ADDRESS_SELECTORS:
        els = driver.find_elements(By.CSS_SELECTOR, css)
        for el in els:
            text = (el.text or "").strip()
            if text and "показать на карте" not in text.lower():
                return re.sub(r"\s+", " ", text)
    return _parse_address_from_contacts(driver)


def _parse_address_from_contacts(driver) -> str:
    from selenium.webdriver.common.by import By

    sections = driver.find_elements(By.CSS_SELECTOR, sel.CONTACTS_SECTION)
    if not sections:
        return ""
    text = (sections[0].text or "").replace("\n", " ")
    text = re.sub(r"\s+", " ", text).strip()
    m = re.search(
        r"Адрес\s+(.+?)(?:\s+Показать на карте|\s+Телефон|\s+Электронная)",
        text,
        re.IGNORECASE,
    )
    if m:
        return m.group(1).strip()
    return ""


def parse_phones(driver) -> list[str]:
    raw = driver.execute_script(_JS_PARSE_PHONES) or []
    if not raw:
        from selenium.webdriver.common.by import By

        raw = [
            (el.text or "").strip()
            or (el.get_attribute("href") or "").replace("tel:", "")
            for el in driver.find_elements(By.CSS_SELECTOR, sel.PHONE_LINK)
        ]
        for section in driver.find_elements(By.CSS_SELECTOR, sel.CONTACTS_SECTION):
            block = (section.text or "").replace("\n", " ")
            for m in _PHONE_TEXT_RE.finditer(block):
                raw.append(m.group(0).strip())
    return normalize_phones(raw)


def parse_leaders(driver, body_text: str = "") -> list[str]:
    """Director + founder names from card DOM (fallback: body text)."""
    leaders = driver.execute_script(_JS_PARSE_LEADERS) or []
    leaders = [n for n in leaders if _is_valid_person_name(n)]
    if leaders:
        return _dedupe_names(leaders)
    return parse_leaders_from_text(body_text)


def parse_leaders_from_text(body_text: str) -> list[str]:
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
        if "учредител" in low:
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
        if not line:
            continue
        name = _fio_from_leader_line(line)
        if name and _is_valid_person_name(name):
            names.append(name)
            continue
        for m in sel.FIO_RE.finditer(line):
            candidate = m.group(1).strip()
            if len(candidate.split()) == 3 and _is_valid_person_name(candidate):
                names.append(candidate)
    return names


def _fio_from_leader_line(line: str) -> str:
    m = sel.LEADER_FIO_RE.search(line)
    if m:
        return m.group(1).strip()
    m2 = sel.FIO_BEFORE_INN_RE.search(line)
    return m2.group(1).strip() if m2 else ""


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


def _dedupe_names(names: list[str]) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for name in names:
        key = name.lower()
        if key in seen:
            continue
        seen.add(key)
        out.append(name)
    return out
