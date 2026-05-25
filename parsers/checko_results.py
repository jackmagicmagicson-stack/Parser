"""Search results list and Bootstrap pagination on checko.ru/select."""

from __future__ import annotations

import logging
import time

from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from parsers.selectors import checko as sel

logger = logging.getLogger(__name__)


def parse_results_range_text(text: str) -> dict[str, int] | None:
    """Parse «Компании с 1 по 25 из 51» → start, end, total."""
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
        const el = document.querySelector(arguments[0]);
        return el ? (el.innerText || '').trim() : '';
        """,
        sel.RESULTS_COUNT,
    )
    return parse_results_range_text(str(text or ""))


def collect_company_links(driver: WebDriver) -> list[str]:
    links = driver.execute_script(
        """
        return Array.from(document.querySelectorAll('a'))
            .filter(a => a.pathname && a.pathname.includes('/company/')
                && !a.pathname.includes('/company/select'))
            .map(a => a.pathname)
            .filter((v, i, arr) => arr.indexOf(v) === i);
        """
    )
    return links or []


def go_next_results_page(driver: WebDriver, prev_end: int) -> bool:
    """Click forward arrow in ul.pagination (Bootstrap, not q-pagination)."""
    clicked = driver.execute_script(
        """
        const pag = document.querySelector(arguments[0]);
        if (!pag) return false;
        const items = Array.from(pag.querySelectorAll('li.page-item'));
        const withSvg = items.filter(li => {
            if (li.classList.contains('disabled') || li.classList.contains('active'))
                return false;
            const a = li.querySelector('a.page-link');
            return a && a.querySelector('svg');
        });
        const next = withSvg[withSvg.length - 1];
        if (!next) return false;
        const link = next.querySelector('a.page-link');
        link.scrollIntoView({ block: 'center' });
        link.click();
        return true;
        """,
        sel.RESULTS_PAGINATION,
    )
    if not clicked:
        return False

    time.sleep(2)
    try:
        WebDriverWait(driver, sel.WAIT_TIMEOUT).until(
            lambda d: (read_results_range(d) or {}).get("end", 0) > prev_end
        )
    except Exception:
        logger.warning("Results page range did not advance after pagination click")
    return True


def needs_another_page(info: dict[str, int], collected: int, limit: int) -> bool:
    if collected >= limit:
        return False
    if info["end"] >= info["total"]:
        return False
    return info["total"] > info["end"] - info["start"] + 1
