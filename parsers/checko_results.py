"""Search results list and Bootstrap pagination on checko.ru/select."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable

from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from parsers.selectors import checko as sel

logger = logging.getLogger(__name__)

ProgressCallback = Callable[[int, str], None] | None

_JS_GO_NEXT_PAGE = """
const prevEnd = arguments[0];
const selectors = [
    '#top .select-section ul.pagination',
    '#top ul.pagination',
    'ul.pagination.justify-content-center',
    'ul.pagination'
];
let pag = null;
for (const s of selectors) {
    pag = document.querySelector(s);
    if (pag) break;
}
if (!pag) return { ok: false, reason: 'pagination-not-found' };

function clickLink(a) {
    if (!a) return false;
    a.scrollIntoView({ block: 'center' });
    a.click();
    return true;
}

const active = pag.querySelector('li.page-item.active');
if (active) {
    let sib = active.nextElementSibling;
    while (sib) {
        if (sib.classList && sib.classList.contains('page-item')
            && !sib.classList.contains('disabled')) {
            const a = sib.querySelector('a.page-link');
            const text = (a && a.innerText || '').trim();
            if (a && (/^\\d+$/.test(text) || a.querySelector('svg'))) {
                if (clickLink(a)) return { ok: true, reason: 'next-sibling' };
            }
        }
        sib = sib.nextElementSibling;
    }
}

const items = Array.from(pag.querySelectorAll('li.page-item'));
const forward = items.filter(li => {
    if (li.classList.contains('disabled') || li.classList.contains('active')) return false;
    const a = li.querySelector('a.page-link');
    if (!a || !a.querySelector('svg')) return false;
    const label = ((a.getAttribute('aria-label') || '') + a.innerText).toLowerCase();
    if (/prev|назад|previous|left|влево/i.test(label)) return false;
    return true;
});
if (forward.length) {
    const a = forward[forward.length - 1].querySelector('a.page-link');
    if (clickLink(a)) return { ok: true, reason: 'forward-svg' };
}

const pages = items.filter(li => {
    const a = li.querySelector('a.page-link');
    const t = (a && a.innerText || '').trim();
    return a && /^\\d+$/.test(t);
});
if (active && pages.length) {
    const cur = parseInt((active.querySelector('a.page-link') || {}).innerText, 10);
    if (!isNaN(cur)) {
        const next = pages.find(li => parseInt(li.querySelector('a.page-link').innerText, 10) === cur + 1);
        if (next && !next.classList.contains('disabled')) {
            if (clickLink(next.querySelector('a.page-link'))) return { ok: true, reason: 'page-number' };
        }
    }
}

return { ok: false, reason: 'no-next-control' };
"""


def parse_results_range_text(text: str) -> dict[str, int] | None:
    """Parse «Компании с 1 по 25 из 852» → start, end, total."""
    m = sel.RESULTS_RANGE_RE.search((text or "").strip())
    if not m:
        return None
    return {
        "start": int(m.group(1)),
        "end": int(m.group(2)),
        "total": int(m.group(3)),
    }


def wait_for_results_list(driver: WebDriver) -> None:
    WebDriverWait(driver, sel.WAIT_TIMEOUT).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, sel.RESULTS_COUNT))
    )


def read_results_range(driver: WebDriver) -> dict[str, int] | None:
    text = driver.execute_script(
        """
        const sels = arguments[0].split(',').map(s => s.trim());
        for (const sel of sels) {
            const el = document.querySelector(sel);
            if (el) return (el.innerText || '').trim();
        }
        return '';
        """,
        sel.RESULTS_COUNT,
    )
    return parse_results_range_text(str(text or ""))


def collect_company_links(driver: WebDriver) -> list[str]:
    links = driver.execute_script(
        """
        const root = document.querySelector('#top') || document;
        return Array.from(root.querySelectorAll('a'))
            .filter(a => a.pathname && a.pathname.includes('/company/')
                && !a.pathname.includes('/company/select'))
            .map(a => a.pathname)
            .filter((v, i, arr) => arr.indexOf(v) === i);
        """
    )
    return links or []


def go_next_results_page(driver: WebDriver, prev_end: int) -> bool:
    """Click next page in Bootstrap ul.pagination; wait until range end advances."""
    result = driver.execute_script(_JS_GO_NEXT_PAGE, prev_end) or {}
    if not result.get("ok"):
        logger.warning("Pagination click failed: %s", result.get("reason"))
        return False

    logger.info("Pagination: %s (prev_end=%s)", result.get("reason"), prev_end)
    time.sleep(2)
    try:
        WebDriverWait(driver, sel.WAIT_TIMEOUT).until(
            lambda d: (read_results_range(d) or {}).get("end", 0) > prev_end
        )
        return True
    except Exception:
        logger.warning(
            "Results range did not advance after pagination (still end=%s)",
            (read_results_range(driver) or {}).get("end"),
        )
        return False


def needs_another_page(info: dict[str, int], collected: int, limit: int) -> bool:
    if collected >= limit:
        return False
    if info["end"] >= info["total"]:
        return False
    page_size = max(1, info["end"] - info["start"] + 1)
    return info["total"] > page_size


def collect_result_links_up_to_limit(
    driver: WebDriver,
    limit: int,
    progress: ProgressCallback = None,
    *,
    max_pages: int = 100,
) -> list[str]:
    """
    Stay on /select results page: gather /company/ links across pages, then parse cards.
    """
    wait_for_results_list(driver)
    seen: set[str] = set()
    ordered: list[str] = []

    for page_num in range(max_pages):
        info = read_results_range(driver)
        if not info:
            logger.warning("Results range text not found on page %d", page_num + 1)
            break

        target = min(limit, info["total"])
        if progress:
            pct = 12 + int(8 * page_num)
            progress(
                pct,
                f"Страница {page_num + 1}: позиции {info['start']}–{info['end']} "
                f"из {info['total']}…",
            )

        new_on_page = 0
        for href in collect_company_links(driver):
            if href in seen:
                continue
            seen.add(href)
            ordered.append(href)
            new_on_page += 1
            if len(ordered) >= target:
                logger.info(
                    "Collected %d links (%d pages, target %d)",
                    len(ordered),
                    page_num + 1,
                    target,
                )
                return ordered

        logger.info(
            "Page %d: +%d links (total %d / %d on site)",
            page_num + 1,
            new_on_page,
            len(ordered),
            info["total"],
        )

        if not needs_another_page(info, len(ordered), target):
            break

        if not go_next_results_page(driver, info["end"]):
            break

    return ordered
