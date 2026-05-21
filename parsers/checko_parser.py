"""Parser for checko.ru advanced search."""

from __future__ import annotations

import logging
import re
import time
from collections.abc import Callable
from typing import Any

from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from config.settings import SETTINGS
from parsers.base_parser import BaseParser
from parsers.models import CompanyRecord, TaskParams
from parsers.selectors import checko as sel
from parsers.webdriver_factory import create_chrome_driver

logger = logging.getLogger(__name__)

ProgressCallback = Callable[[int, str], None] | None

REVENUE_RUBLES_PER_MLN = 1_000_000
OKVED_CODE_RE = re.compile(r"\b\d{2}\.\d{1,2}(?:\.\d{1,2})?\b")
LEADER_RE = re.compile(
    r"(?:Генеральный директор|директор|руководитель)[^\n]{0,40}?([А-ЯЁ][а-яё]+(?:\s+[А-ЯЁ][а-яё]+){2,3})",
    re.IGNORECASE,
)


class CheckoParser(BaseParser):
    site = "checko"

    def __init__(
        self,
        driver_factory: Callable[[], WebDriver] = create_chrome_driver,
        settings: dict[str, Any] | None = None,
    ) -> None:
        self._driver_factory = driver_factory
        self._settings = settings or SETTINGS

    def fetch_categories(self) -> list[dict]:
        """Fetch OKVED section categories (A–U) from activity modal."""
        categories, _ = self._fetch_filters()
        return categories

    def fetch_regions(self) -> list[dict]:
        """Fetch Russian regions/subjects from region modal."""
        _, regions = self._fetch_filters()
        return regions

    def _fetch_filters(self) -> tuple[list[dict], list[dict]]:
        driver = self._driver_factory()
        try:
            self._open_page(driver)
            categories = self._scrape_activity_modal(driver)
            regions = self._scrape_regions_modal(driver)
            return categories, regions
        finally:
            driver.quit()

    def run_task(
        self,
        params: TaskParams,
        progress: ProgressCallback = None,
    ) -> list[CompanyRecord]:
        driver = self._driver_factory()
        try:
            return self._run_task_with_driver(driver, params, progress)
        finally:
            driver.quit()

    def _run_task_with_driver(
        self,
        driver: WebDriver,
        params: TaskParams,
        progress: ProgressCallback,
    ) -> list[CompanyRecord]:
        self._emit(progress, 5, "Открытие браузера…")
        self._open_page(driver)
        self._detect_captcha(driver)

        self._emit(progress, 10, "Заполнение фильтров…")
        self._fill_form(driver, params)
        self._click_apply(driver)
        self._sleep()

        links = self._collect_company_links(driver)
        if not links:
            self._emit(progress, 100, "Ничего не найдено")
            return []

        collected: list[CompanyRecord] = []
        limit = params.limit
        max_pages = int(self._settings.get("MAX_PAGES", 100))

        for page in range(max_pages):
            if page > 0:
                if not self._go_next_page(driver):
                    break
                links = self._collect_company_links(driver)
                self._sleep()

            for href in links:
                if len(collected) >= limit:
                    break
                try:
                    record = self._parse_company_page(driver, href)
                    if record and record.company_name:
                        collected.append(record)
                        pct = 10 + int(80 * len(collected) / max(limit, 1))
                        self._emit(
                            progress,
                            min(pct, 95),
                            f"Собрано {len(collected)} / {limit}",
                        )
                except Exception as exc:
                    logger.warning("Skip company %s: %s", href, exc)
                self._sleep()

            if len(collected) >= limit:
                break

        self._emit(progress, 100, f"Готово: {len(collected)} компаний")
        return collected[:limit]

    def _open_page(self, driver: WebDriver) -> None:
        driver.get(sel.ADVANCED_SEARCH_URL)
        WebDriverWait(driver, sel.WAIT_TIMEOUT).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "main"))
        )
        time.sleep(1)

    def _open_modal_by_value(self, driver: WebDriver, value_substr: str) -> None:
        for inp in driver.find_elements(By.CSS_SELECTOR, "input.q-field__native[readonly]"):
            if value_substr in (inp.get_attribute("value") or "").lower():
                driver.execute_script("arguments[0].click();", inp)
                WebDriverWait(driver, sel.WAIT_TIMEOUT).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, sel.MODAL_SHOW))
                )
                time.sleep(sel.MODAL_WAIT)
                return
        raise TimeoutException(f"Не найдено поле фильтра: {value_substr}")

    def _close_modal(self, driver: WebDriver) -> None:
        done = driver.find_elements(By.XPATH, sel.MODAL_DONE_BUTTON)
        if done:
            driver.execute_script("arguments[0].click();", done[0])
        else:
            close = driver.find_elements(By.CSS_SELECTOR, sel.MODAL_CLOSE)
            if close:
                close[0].click()
        time.sleep(0.5)

    def _modal_body_lines(self, driver: WebDriver) -> list[str]:
        body = driver.find_element(By.CSS_SELECTOR, sel.MODAL_BODY)
        return [ln.strip() for ln in body.text.split("\n") if ln.strip()]

    def _scrape_activity_modal(self, driver: WebDriver) -> list[dict]:
        self._open_modal_by_value(driver, sel.ACTIVITY_INPUT_VALUE)
        categories = []
        for line in self._modal_body_lines(driver):
            m = sel.CATEGORY_LINE.match(line)
            if m:
                categories.append(
                    {"category_code": m.group(1), "category_name": f"{m.group(1)} {m.group(2)}"}
                )
        self._close_modal(driver)
        logger.info("Fetched %d categories", len(categories))
        return categories

    def _scrape_regions_modal(self, driver: WebDriver) -> list[dict]:
        self._open_modal_by_value(driver, sel.REGION_INPUT_VALUE)
        regions: list[dict] = []
        seen: set[str] = set()

        districts = [
            ln
            for ln in self._modal_body_lines(driver)
            if sel.FEDERAL_DISTRICT_SUFFIX in ln.lower() and "arrow" not in ln.lower()
        ]

        for district in districts:
            self._click_modal_row(driver, district)
            time.sleep(0.8)
            for line in self._modal_body_lines(driver):
                m = sel.REGION_LINE.match(line)
                if m and m.group(1) not in seen:
                    seen.add(m.group(1))
                    regions.append(
                        {
                            "region_code": m.group(1),
                            "region_name": m.group(2).strip(),
                        }
                    )

        self._close_modal(driver)
        logger.info("Fetched %d regions", len(regions))
        return regions

    def _click_modal_row(self, driver: WebDriver, text: str) -> None:
        driver.execute_script(
            """
            const target = arguments[0];
            const nodes = document.querySelectorAll('.modal.show .modal-body *');
            for (const el of nodes) {
                if ((el.innerText || '').trim() === target) {
                    el.click();
                    return;
                }
            }
            """,
            text,
        )

    def _select_modal_items(
        self,
        driver: WebDriver,
        value_substr: str,
        names: list[str],
    ) -> None:
        self._open_modal_by_value(driver, value_substr)
        for name in names:
            search_inputs = driver.find_elements(By.CSS_SELECTOR, sel.MODAL_SEARCH_INPUT)
            if search_inputs:
                search_inputs[0].clear()
                search_inputs[0].send_keys(name)
                time.sleep(1)
            self._click_modal_row_by_substring(driver, name)
            time.sleep(0.3)
        self._close_modal(driver)

    def _click_modal_row_by_substring(self, driver: WebDriver, substring: str) -> None:
        driver.execute_script(
            """
            const sub = arguments[0].toLowerCase();
            const nodes = document.querySelectorAll('.modal.show .q-checkbox, .modal.show .modal-body *');
            for (const el of nodes) {
                const t = (el.innerText || '').trim();
                if (!t || t.length > 120) continue;
                const tl = t.toLowerCase();
                if (tl.startsWith(sub + ' ') || tl === sub || tl.includes(sub)) {
                    el.click();
                    return true;
                }
            }
            return false;
            """,
            substring,
        )

    def _fill_form(self, driver: WebDriver, params: TaskParams) -> None:
        if params.category_code:
            self._select_modal_items(
                driver,
                sel.ACTIVITY_INPUT_VALUE,
                [params.category_code],
            )

        if params.regions:
            self._select_modal_items(driver, sel.REGION_INPUT_VALUE, params.regions)

        self._set_status(driver, params.status)
        self._fill_okved_filter(driver, params.okved_filter)
        self._fill_revenue(driver, params.revenue_min_mln, params.revenue_max_mln)

    def _set_status(self, driver: WebDriver, status: str) -> None:
        toggles = driver.find_elements(By.CSS_SELECTOR, sel.Q_TOGGLE)
        target = None
        for t in toggles:
            if sel.STATUS_TOGGLE_LABEL in (t.text or "").lower():
                target = t
                break
        if not target:
            return
        want_active = status.lower() in ("действующее", "active", "")
        checked = target.get_attribute("aria-checked") == "true"
        if want_active != checked:
            driver.execute_script("arguments[0].click();", target)

    def _fill_okved_filter(self, driver: WebDriver, okved_filter: str) -> None:
        if not okved_filter.strip():
            return
        inputs = driver.find_elements(By.CSS_SELECTOR, sel.OKVED_FILTER_INPUT)
        for inp in inputs:
            if inp.is_displayed() and inp.is_enabled():
                inp.clear()
                inp.send_keys(okved_filter.strip())
                return

    def _fill_revenue(self, driver: WebDriver, min_mln: float, max_mln: float) -> None:
        if min_mln <= 0 and max_mln <= 0:
            return
        toggles = driver.find_elements(By.CSS_SELECTOR, sel.Q_TOGGLE)
        for t in toggles:
            if sel.REVENUE_TOGGLE_LABEL in (t.text or ""):
                if t.get_attribute("aria-checked") != "true":
                    driver.execute_script("arguments[0].click();", t)
                time.sleep(0.5)
                break

        inputs = [
            inp
            for inp in driver.find_elements(By.CSS_SELECTOR, "input.q-field__native")
            if inp.is_displayed() and not inp.get_attribute("readonly") and inp.get_attribute("type") != "search"
        ]
        revenue_inputs = inputs[-2:] if len(inputs) >= 2 else inputs
        values = []
        if min_mln > 0:
            values.append(str(int(min_mln * REVENUE_RUBLES_PER_MLN)))
        if max_mln > 0:
            values.append(str(int(max_mln * REVENUE_RUBLES_PER_MLN)))
        for inp, val in zip(revenue_inputs, values):
            inp.clear()
            inp.send_keys(val)

    def _click_apply(self, driver: WebDriver) -> None:
        driver.execute_script(
            """
            const btn = Array.from(document.querySelectorAll('button'))
                .find(b => b.innerText.trim() === arguments[0]);
            if (btn) { btn.scrollIntoView({block:'center'}); btn.click(); }
            """,
            sel.APPLY_BUTTON_TEXT,
        )
        time.sleep(3)

    def _collect_company_links(self, driver: WebDriver) -> list[str]:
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

    def _go_next_page(self, driver: WebDriver) -> bool:
        clicked = driver.execute_script(
            """
            const candidates = Array.from(document.querySelectorAll('.q-pagination button, .q-pagination a'));
            for (const el of candidates) {
                const label = (el.getAttribute('aria-label') || '') + (el.innerText || '');
                if (/next|след|далее|вперед/i.test(label) && !el.disabled) {
                    el.click();
                    return true;
                }
            }
            return false;
            """
        )
        if clicked:
            time.sleep(2)
        return bool(clicked)

    def _parse_company_page(self, driver: WebDriver, path: str) -> CompanyRecord | None:
        url = f"https://checko.ru{path}" if path.startswith("/") else path
        driver.get(url)
        WebDriverWait(driver, sel.WAIT_TIMEOUT).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, sel.COMPANY_NAME))
        )
        time.sleep(1)
        self._detect_captcha(driver)

        name = driver.find_element(By.CSS_SELECTOR, sel.COMPANY_NAME).text.strip()
        phones = [
            (el.text or "").strip() or el.get_attribute("href", "").replace("tel:", "")
            for el in driver.find_elements(By.CSS_SELECTOR, sel.PHONE_LINK)
        ]
        phones = normalize_phones(phones)

        body = driver.find_element(By.TAG_NAME, "body").text
        okved = ""
        codes = OKVED_CODE_RE.findall(body)
        for code in codes:
            if len(code) <= 8 and not code.startswith("77"):
                okved = code
                break

        category = ""
        cat_m = re.search(r"ОКВЭД[^\"]*\"([^\"]+)\"", body)
        if cat_m:
            category = cat_m.group(1).strip()
        elif "ОКВЭД" in body:
            snip = re.search(r"ОКВЭД[^\n]{0,120}", body)
            if snip:
                category = snip.group(0).replace("ОКВЭД", "").strip(" :-")

        leaders: list[str] = []
        for m in LEADER_RE.finditer(body):
            name_part = m.group(1).strip()
            if (
                name_part
                and len(name_part.split()) >= 2
                and "является" not in name_part.lower()
                and name_part not in leaders
            ):
                leaders.append(name_part)

        return CompanyRecord(
            company_name=name,
            okved=okved,
            category=category,
            phones=phones,
            leaders=leaders,
        )

    def _detect_captcha(self, driver: WebDriver) -> None:
        src = driver.page_source.lower()
        if "captcha" in src or "подтвердите, что вы не робот" in src:
            raise WebDriverException(
                "Обнаружена CAPTCHA на checko.ru. Решите её вручную в браузере или повторите позже."
            )

    def _sleep(self) -> None:
        time.sleep(float(self._settings.get("SLEEP_BETWEEN_REQUESTS", 2.0)))

    @staticmethod
    def _emit(progress: ProgressCallback, pct: int, msg: str) -> None:
        if progress:
            progress(pct, msg)


def normalize_phones(raw: str | list[str]) -> list[str]:
    if isinstance(raw, str):
        raw = [p.strip() for p in raw.replace(";", ",").split(",") if p.strip()]
    return [p for p in raw if p]
