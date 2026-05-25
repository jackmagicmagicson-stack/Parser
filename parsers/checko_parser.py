"""Parser for checko.ru advanced search."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from typing import Any

from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from config.settings import SETTINGS
from parsers import checko_card, checko_modals, checko_sidebar
from parsers.category_merge import merge_category_rows
from parsers.checko_modals import _is_shallow_activity_cache
from parsers.base_parser import BaseParser
from parsers.company_text import REVENUE_RUBLES_PER_MLN
from parsers.models import CompanyRecord, TaskParams
from parsers.selectors import checko as sel
from parsers.webdriver_factory import create_chrome_driver

logger = logging.getLogger(__name__)

ProgressCallback = Callable[[int, str], None] | None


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
        categories, _ = self.fetch_filters()
        return categories

    def fetch_regions(self) -> list[dict]:
        _, regions = self.fetch_filters()
        return regions

    def fetch_filters(
        self,
        progress: ProgressCallback = None,
    ) -> tuple[list[dict], list[dict]]:
        driver = self._driver_factory()
        try:
            self._emit(progress, 5, "Открытие checko.ru…")
            self._open_page(driver)
            checko_modals.wait_for_page_ready(driver)

            self._emit(progress, 15, "Виды деятельности (модалка)…")
            categories = checko_modals.scrape_activity_tree_modal(
                driver, progress=lambda p, m: self._emit(progress, p, m)
            )

            if not categories:
                categories = self._scrape_activity_modal_fallback(driver)

            self._emit(progress, 50, "Загрузка регионов (q-tree)…")
            regions = checko_modals.scrape_region_tree_modal(
                driver, progress=lambda p, m: self._emit(progress, p, m)
            )
            if not regions:
                regions = self._scrape_regions_modal_fallback(driver)

            deep = sum(1 for r in categories if "/" in r.get("category_code", ""))
            self._emit(
                progress,
                100,
                f"Готово: {len(categories)} видов деятельности ({deep} вложенных), "
                f"{len(regions)} регионов",
            )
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
            if len(params.regions) <= 1:
                return self._run_task_with_driver(driver, params, progress)
            return self._run_task_multi_region(driver, params, progress)
        finally:
            driver.quit()

    def _run_task_multi_region(
        self,
        driver: WebDriver,
        params: TaskParams,
        progress: ProgressCallback,
    ) -> list[CompanyRecord]:
        collected: list[CompanyRecord] = []
        seen_urls: set[str] = set()
        limit = params.limit

        for idx, region in enumerate(params.regions):
            if len(collected) >= limit:
                break
            region_specs = [
                r
                for r in params.region_specs
                if region in (r.get("region_name"), f"{r.get('region_code', '')} {r.get('region_name', '')}".strip())
            ]
            sub = TaskParams(
                site=params.site,
                activity_paths=params.activity_paths,
                regions=[region],
                region_specs=region_specs,
                status=params.status,
                okved_filter=params.okved_filter,
                revenue_min_mln=params.revenue_min_mln,
                revenue_max_mln=params.revenue_max_mln,
                limit=limit - len(collected),
            )
            self._emit(
                progress,
                5 + int(5 * idx / max(len(params.regions), 1)),
                f"Регион {region} ({idx + 1}/{len(params.regions)})…",
            )
            batch = self._run_task_with_driver(driver, sub, progress, reset_page=True)
            for rec in batch:
                key = rec.company_name.lower()
                if key in seen_urls:
                    continue
                seen_urls.add(key)
                collected.append(rec)
                if len(collected) >= limit:
                    break

        self._emit(progress, 100, f"Готово: {len(collected)} компаний")
        return collected[:limit]

    def _run_task_with_driver(
        self,
        driver: WebDriver,
        params: TaskParams,
        progress: ProgressCallback,
        *,
        reset_page: bool = False,
    ) -> list[CompanyRecord]:
        if reset_page or "search/advanced" not in (driver.current_url or ""):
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
                    record = self._parse_company_page(driver, href, params)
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

        if len(params.regions) <= 1:
            self._emit(progress, 100, f"Готово: {len(collected)} компаний")
        return collected[:limit]

    def _open_page(self, driver: WebDriver) -> None:
        driver.get(sel.ADVANCED_SEARCH_URL)
        WebDriverWait(driver, sel.WAIT_TIMEOUT).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "main"))
        )
        try:
            checko_modals.wait_for_page_ready(driver)
        except TimeoutException:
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

    def _scrape_activity_modal_fallback(self, driver: WebDriver) -> list[dict]:
        self._open_modal_by_value(driver, sel.ACTIVITY_INPUT_VALUE)
        categories = []
        for line in self._modal_body_lines(driver):
            m = sel.CATEGORY_TOP_LINE.match(line)
            if m:
                categories.append(
                    {
                        "category_code": m.group(1),
                        "category_name": f"{m.group(1)} {m.group(2)}",
                    }
                )
        self._close_modal(driver)
        logger.info("Modal fallback: %d categories", len(categories))
        return categories

    def _scrape_regions_modal_fallback(self, driver: WebDriver) -> list[dict]:
        self._open_modal_by_value(driver, sel.REGION_INPUT_VALUE)
        regions: list[dict] = []
        seen: set[str] = set()
        districts = [
            ln
            for ln in self._modal_body_lines(driver)
            if sel.FEDERAL_DISTRICT_SUFFIX in ln.lower()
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
                            "district": district,
                        }
                    )
        self._close_modal(driver)
        logger.info("Modal fallback: %d regions", len(regions))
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

    @staticmethod
    def _sidebar_available(driver: WebDriver) -> bool:
        return bool(driver.find_elements(By.CSS_SELECTOR, sel.SELECT_ACCORDION))

    def _fill_form(self, driver: WebDriver, params: TaskParams) -> None:
        if params.regions:
            checko_modals.select_regions(
                driver, params.regions, params.region_specs
            )
        if params.activity_paths:
            checko_modals.select_category_paths(driver, params.activity_paths)
        self._set_status(driver, params.status)
        self._fill_okved_filter(driver, params.okved_filter)
        checko_modals.set_financial_revenue(
            driver,
            params.revenue_min_mln,
            params.revenue_max_mln,
            rubles_per_mln=REVENUE_RUBLES_PER_MLN,
        )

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

    def _click_apply(self, driver: WebDriver) -> None:
        driver.execute_script(
            """
            const label = arguments[0];
            const scoped = Array.from(
                document.querySelectorAll('#lsc #vue button.q-btn, #lsc button.q-btn')
            );
            let btn = scoped.find(b => (b.innerText || '').trim().includes(label));
            if (!btn) {
                btn = Array.from(document.querySelectorAll('button'))
                    .find(b => (b.innerText || '').trim() === label);
            }
            if (btn) {
                btn.scrollIntoView({ block: 'center' });
                btn.click();
            }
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

    def _parse_company_page(
        self,
        driver: WebDriver,
        path: str,
        params: TaskParams,
    ) -> CompanyRecord | None:
        url = f"https://checko.ru{path}" if path.startswith("/") else path
        driver.get(url)
        WebDriverWait(driver, sel.WAIT_TIMEOUT).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, sel.COMPANY_NAME))
        )
        time.sleep(1)
        self._detect_captcha(driver)

        body = driver.find_element(By.TAG_NAME, "body").text
        name = checko_card.parse_company_name(driver)
        phones = checko_card.parse_phones(driver)
        category = checko_card.parse_activities(body, params.activity_paths)
        leaders = checko_card.parse_leaders(body)
        activity_path = params.activity_paths[0] if params.activity_paths else ""

        return CompanyRecord(
            company_name=name,
            category=category,
            phones=phones,
            leaders=leaders,
            activity_path=activity_path,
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
