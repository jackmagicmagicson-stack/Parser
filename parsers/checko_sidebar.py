"""Sidebar #select-accordion interactions on checko.ru/search/advanced."""

from __future__ import annotations

import logging
import time
from typing import Any

from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from parsers.category_paths import build_child_path
from parsers.selectors import checko as sel

logger = logging.getLogger(__name__)


def _sleep(sec: float | None = None) -> None:
    time.sleep(sec if sec is not None else sel.SIDEBAR_EXPAND_SLEEP)


def _section_keywords_match(text: str, keywords: tuple[str, ...]) -> bool:
    low = text.lower()
    return any(kw in low for kw in keywords)


def find_section_body(driver: WebDriver, keywords: tuple[str, ...]):
    """Return accordion body element for section whose header matches keywords."""
    items = driver.find_elements(By.CSS_SELECTOR, sel.ACCORDION_ITEM)
    for item in items:
        header_text = item.text.split("\n")[0] if item.text else ""
        if _section_keywords_match(header_text, keywords):
            btn = item.find_elements(By.CSS_SELECTOR, sel.ACCORDION_BUTTON)
            if btn:
                if btn[0].get_attribute("aria-expanded") != "true":
                    driver.execute_script("arguments[0].click();", btn[0])
                    _sleep()
            bodies = item.find_elements(By.CSS_SELECTOR, ".accordion-body")
            if bodies:
                return bodies[0]
    return None


def expand_section(driver: WebDriver, keywords: tuple[str, ...]) -> Any | None:
    return find_section_body(driver, keywords)


def _click_by_text_in_root(driver: WebDriver, root, text: str, *, partial: bool = True) -> bool:
    target = text.strip().lower()
    if not target:
        return False
    clicked = driver.execute_script(
        """
        const root = arguments[0];
        const target = arguments[1];
        const partial = arguments[2];
        const nodes = root.querySelectorAll(
            '.accordion-button, button, [role="button"], .q-checkbox, label, span, div'
        );
        for (const el of nodes) {
            const t = (el.innerText || '').trim().toLowerCase();
            if (!t || t.length > 200) continue;
            const ok = partial
                ? (t === target || t.startsWith(target + ' ') || t.includes(target))
                : (t === target);
            if (ok) {
                el.scrollIntoView({ block: 'center' });
                el.click();
                return true;
            }
        }
        return false;
        """,
        root,
        target,
        partial,
    )
    return bool(clicked)


def _toggle_checkbox_in_root(driver: WebDriver, root, label: str) -> bool:
    target = label.strip().lower()
    return bool(
        driver.execute_script(
            """
            const root = arguments[0];
            const target = arguments[1];
            const boxes = root.querySelectorAll('.q-checkbox');
            for (const box of boxes) {
                const t = (box.innerText || '').trim().toLowerCase();
                if (!t) continue;
                if (t === target || t.startsWith(target + ' ')
                    || t.includes(target) || target.includes(t)) {
                    const aria = box.getAttribute('aria-checked');
                    if (aria !== 'true') {
                        box.scrollIntoView({ block: 'center' });
                        box.click();
                    }
                    return true;
                }
            }
            const nodes = root.querySelectorAll('*');
            for (const el of nodes) {
                const t = (el.innerText || '').trim().toLowerCase();
                if (!t || t.length > 120) continue;
                if (t.startsWith(target + ' ') || t === target || t.includes(target)) {
                    el.scrollIntoView({ block: 'center' });
                    el.click();
                    return true;
                }
            }
            return false;
            """,
            root,
            target,
        )
    )


def scrape_categories_from_sidebar(driver: WebDriver) -> list[dict]:
    """Walk activity section up to MAX_CATEGORY_DEPTH; collect checkbox rows."""
    body = expand_section(driver, sel.SECTION_ACTIVITY_KEYWORDS)
    if body is None:
        logger.warning("Activity section not found in sidebar; trying modal fallback")
        return []

    collected: dict[str, dict] = {}

    def walk(root, parent: str, depth: int) -> None:
        if depth > sel.MAX_CATEGORY_DEPTH:
            return
        checkboxes = root.find_elements(By.CSS_SELECTOR, sel.Q_CHECKBOX)
        for cb in checkboxes:
            label = (cb.text or "").strip()
            if not label or len(label) > 200:
                continue
            path = build_child_path(parent, label)
            if not path:
                continue
            if path not in collected:
                collected[path] = {
                    "category_code": path,
                    "category_name": label,
                }

        expandables = driver.execute_script(
            """
            const root = arguments[0];
            return Array.from(root.querySelectorAll('.accordion-button, .accordion-item > button'))
                .map(el => (el.innerText || '').trim())
                .filter(t => t && t.length < 120);
            """,
            root,
        ) or []

        for title in expandables:
            if not title or sel.FEDERAL_DISTRICT_SUFFIX in title.lower():
                continue
            child_path = build_child_path(parent, title)
            if not child_path:
                continue
            if child_path not in collected:
                collected[child_path] = {
                    "category_code": child_path,
                    "category_name": title,
                }
            if depth >= sel.MAX_CATEGORY_DEPTH:
                continue
            if _click_by_text_in_root(driver, root, title):
                _sleep(0.4)
                sub_bodies = root.find_elements(By.CSS_SELECTOR, ".accordion-body")
                for sub in sub_bodies:
                    if sub.is_displayed():
                        walk(sub, child_path, depth + 1)

    walk(body, "", 1)
    return sorted(collected.values(), key=lambda r: r["category_code"])


def scrape_regions_from_sidebar(driver: WebDriver) -> list[dict]:
    """Two-level region tree: federal district -> subject checkboxes."""
    body = expand_section(driver, sel.SECTION_REGION_KEYWORDS)
    if body is None:
        return []

    regions: list[dict] = []
    seen: set[str] = set()

    district_titles = driver.execute_script(
        """
        const root = arguments[0];
        return Array.from(root.querySelectorAll('.accordion-button, button'))
            .map(el => (el.innerText || '').trim())
            .filter(t => t && /федеральный округ/i.test(t));
        """,
        body,
    ) or []

    if not district_titles:
        for line in (body.text or "").split("\n"):
            m = sel.REGION_LINE.match(line.strip())
            if m and m.group(1) not in seen:
                seen.add(m.group(1))
                regions.append(
                    {
                        "region_code": m.group(1),
                        "region_name": m.group(2).strip(),
                        "district": "",
                    }
                )
        return regions

    for district in district_titles:
        if _click_by_text_in_root(driver, body, district, partial=False):
            _sleep(0.6)
        for line in (body.text or "").split("\n"):
            m = sel.REGION_LINE.match(line.strip())
            if m and m.group(1) not in seen:
                seen.add(m.group(1))
                regions.append(
                    {
                        "region_code": m.group(1),
                        "region_name": m.group(2).strip(),
                        "district": district,
                    }
                )

    return regions


def select_category_paths(driver: WebDriver, paths: list[str]) -> None:
    if not paths:
        return
    body = expand_section(driver, sel.SECTION_ACTIVITY_KEYWORDS)
    if body is None:
        return
    for path in paths:
        label = path.split("/")[-1]
        parts = path.split("/")
        parent_body = body
        for i, part in enumerate(parts[:-1]):
            prefix = "/".join(parts[: i + 1])
            _click_by_text_in_root(driver, parent_body, part)
            _sleep(0.3)
        _toggle_checkbox_in_root(driver, parent_body, label)
        _sleep(sel.CHECKBOX_CLICK_SLEEP)


def select_regions(driver: WebDriver, region_names: list[str]) -> None:
    if not region_names:
        return
    body = expand_section(driver, sel.SECTION_REGION_KEYWORDS)
    if body is None:
        return
    districts = driver.execute_script(
        """
        const root = arguments[0];
        return Array.from(root.querySelectorAll('.accordion-button'))
            .map(el => (el.innerText || '').trim())
            .filter(t => /федеральный округ/i.test(t));
        """,
        body,
    ) or []

    for name in region_names:
        matched = False
        for district in districts:
            _click_by_text_in_root(driver, body, district, partial=False)
            _sleep(0.4)
            if _toggle_checkbox_in_root(driver, body, name):
                matched = True
                break
        if not matched:
            _toggle_checkbox_in_root(driver, body, name)
        _sleep(sel.CHECKBOX_CLICK_SLEEP)


def set_financial_revenue(
    driver: WebDriver,
    min_mln: float,
    max_mln: float,
    *,
    rubles_per_mln: int = 1_000_000,
) -> None:
    if min_mln <= 0 and max_mln <= 0:
        return
    body = expand_section(driver, sel.SECTION_FINANCIAL_KEYWORDS)
    if body is None:
        logger.warning("Financial reporting section not found")
        return

    toggles = body.find_elements(By.CSS_SELECTOR, sel.Q_TOGGLE)
    for toggle in toggles:
        inner = toggle.find_elements(By.CSS_SELECTOR, ".q-toggle__inner")
        if inner and "falsy" in (inner[0].get_attribute("class") or ""):
            driver.execute_script("arguments[0].click();", toggle)
            _sleep(0.5)
            break
        if toggle.get_attribute("aria-checked") != "true":
            driver.execute_script("arguments[0].click();", toggle)
            _sleep(0.5)
            break

    values: list[str] = []
    if min_mln > 0:
        values.append(str(int(min_mln * rubles_per_mln)))
    if max_mln > 0:
        values.append(str(int(max_mln * rubles_per_mln)))

    inputs = [
        inp
        for inp in body.find_elements(By.CSS_SELECTOR, sel.REVENUE_INPUT_SELECTOR)
        if inp.is_displayed() and inp.is_enabled()
    ]
    for inp, val in zip(inputs[: len(values)], values):
        inp.clear()
        inp.send_keys(val)


def wait_for_accordion(driver: WebDriver) -> None:
    WebDriverWait(driver, sel.WAIT_TIMEOUT).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, sel.SELECT_ACCORDION))
    )
