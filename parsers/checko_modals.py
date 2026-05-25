"""Activity and region filter modals (q-tree + q-checkbox) on checko.ru."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable

from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from parsers.category_merge import merge_category_rows
from parsers.category_paths import build_child_path
from parsers.selectors import checko as sel

logger = logging.getLogger(__name__)

_JS_EXPAND_ALL_ARROWS = """
const root = arguments[0];
const maxRounds = arguments[1];
let totalClicks = 0;
for (let r = 0; r < maxRounds; r++) {
    let clicked = false;
    const parents = root.querySelectorAll('.q-tree__node--parent');
    parents.forEach(node => {
        const childrenWrap = node.querySelector(
            ':scope > .q-tree__children, :scope > .q-tree__node-collapsible .q-tree__children'
        );
        const childCount = childrenWrap
            ? childrenWrap.querySelectorAll(':scope > .q-tree__node').length
            : 0;
        const expanded = node.getAttribute('aria-expanded') === 'true';
        if (!expanded || childCount === 0) {
            const arrow = node.querySelector(':scope > .q-tree__node-header .q-tree__arrow');
            const header = node.querySelector(':scope > .q-tree__node-header');
            const target = arrow || header;
            if (target) {
                target.scrollIntoView({ block: 'nearest' });
                target.click();
                clicked = true;
                totalClicks++;
            }
        }
    });
    if (!clicked) break;
}
return totalClicks;
"""

_JS_COLLECT_TREE = """
const root = arguments[0];
const maxDepth = arguments[1];
const out = [];

function nodeLabel(node) {
    const header = node.querySelector(':scope > .q-tree__node-header');
    if (!header) return '';
    const clone = header.cloneNode(true);
    clone.querySelectorAll('.q-tree__arrow, i, .q-checkbox').forEach(el => el.remove());
    return (clone.innerText || '').trim().replace(/\\s+/g, ' ');
}

function pathFromLabels(labels) {
    let path = '';
    for (const label of labels) {
        const top = /^([A-ZА-Я])\\s+(.+)$/u.exec(label);
        const code = /\\b(\\d{2}(?:\\.\\d{1,2}){0,2})\\b/.exec(label);
        if (!path && top) path = top[1];
        else if (path && code) path = path + '/' + code[1];
        else if (path) path = path + '/' + label.slice(0, 40);
        else if (code) path = code[1];
    }
    return path;
}

function ancestorChain(node) {
    const chain = [];
    let cur = node;
    while (cur && cur !== root) {
        if (cur.classList && cur.classList.contains('q-tree__node')) {
            chain.unshift(cur);
        }
        let parent = cur.parentElement;
        let found = null;
        while (parent && parent !== root) {
            if (parent.classList && parent.classList.contains('q-tree__node')) {
                found = parent;
                break;
            }
            parent = parent.parentElement;
        }
        if (!found) break;
        cur = found;
    }
    return chain;
}

root.querySelectorAll('.q-tree__node').forEach(node => {
    const chain = ancestorChain(node);
    const depth = chain.length;
    if (depth < 1 || depth > maxDepth) return;
    const labels = chain.map(nodeLabel).filter(Boolean);
    if (!labels.length) return;
    const path = pathFromLabels(labels);
    if (!path) return;
    out.push({ path, label: labels[labels.length - 1], depth });
});
return out;
"""

_JS_CLICK_ROOT_CHILD_ARROWS = """
const root = arguments[0];
const index = arguments[1];
const roots = Array.from(root.querySelectorAll(':scope > .q-tree__node'));
const node = roots[index];
if (!node) return false;
const arrow = node.querySelector(':scope > .q-tree__node-header .q-tree__arrow');
const header = node.querySelector(':scope > .q-tree__node-header');
const target = arrow || header;
if (!target) return false;
target.scrollIntoView({ block: 'nearest' });
target.click();
return true;
"""

_JS_COLLECT_REGIONS = """
const root = arguments[0];
const out = [];
let district = '';

function nodeLabel(node) {
    const header = node.querySelector(':scope > .q-tree__node-header');
    if (!header) return '';
    const clone = header.cloneNode(true);
    clone.querySelectorAll('.q-tree__arrow, i, .q-checkbox').forEach(el => el.remove());
    return (clone.innerText || '').trim().replace(/\\s+/g, ' ');
}

root.querySelectorAll('.q-tree__node').forEach(node => {
    const label = nodeLabel(node);
    if (!label) return;
    if (/федеральный округ/i.test(label)) {
        district = label;
        return;
    }
    const m = label.match(/^(\\d{2})\\s+(.+)$/);
    if (m) {
        out.push({ code: m[1], name: m[2].trim(), district });
    }
});
return out;
"""

_JS_TOGGLE_CHECKBOX = """
const root = arguments[0];
const target = arguments[1].toLowerCase();
for (const box of root.querySelectorAll('.q-checkbox')) {
    const t = (box.innerText || '').trim().toLowerCase();
    if (!t) continue;
    if (t === target || t.startsWith(target + ' ') || t.includes(target)) {
        if (box.getAttribute('aria-checked') !== 'true') {
            box.scrollIntoView({ block: 'center' });
            box.click();
        }
        return true;
    }
}
for (const node of root.querySelectorAll('.q-tree__node')) {
    const header = node.querySelector('.q-tree__node-header');
    if (!header) continue;
    const t = (header.innerText || '').replace(/\\s+/g, ' ').trim().toLowerCase();
    if (!t || t.length > 120) continue;
    if (t.startsWith(target + ' ') || t === target || t.includes(target)) {
        const box = node.querySelector('.q-checkbox');
        if (box && box.getAttribute('aria-checked') !== 'true') {
            box.click();
            return true;
        }
        header.scrollIntoView({ block: 'center' });
        header.click();
        return true;
    }
}
return false;
"""


def _sleep(sec: float | None = None) -> None:
    time.sleep(sec if sec is not None else sel.TREE_EXPAND_SLEEP)


def open_filter_modal(driver: WebDriver, value_substr: str) -> None:
    for inp in driver.find_elements(By.CSS_SELECTOR, "input.q-field__native[readonly]"):
        if value_substr in (inp.get_attribute("value") or "").lower():
            driver.execute_script("arguments[0].click();", inp)
            WebDriverWait(driver, sel.WAIT_TIMEOUT).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, sel.MODAL_SHOW))
            )
            _sleep(sel.MODAL_WAIT)
            return
    raise TimeoutException(f"Не найдено поле фильтра: {value_substr}")


def close_filter_modal(driver: WebDriver) -> None:
    done = driver.find_elements(By.XPATH, sel.MODAL_DONE_BUTTON)
    if done:
        driver.execute_script("arguments[0].click();", done[0])
    else:
        close = driver.find_elements(By.CSS_SELECTOR, sel.MODAL_CLOSE)
        if close:
            close[0].click()
    _sleep(0.5)


def _find_tree(driver: WebDriver, selectors: str) -> WebElement | None:
    for selector in selectors.split(","):
        found = driver.find_elements(By.CSS_SELECTOR, selector.strip())
        if found:
            return found[0]
    return None


def _is_shallow_activity_cache(rows: list[dict]) -> bool:
    """True when only top-level letter codes were collected (no F/41/41.20)."""
    if not rows:
        return True
    return all("/" not in r.get("category_code", "") for r in rows)


def _refind_activity_tree(driver: WebDriver, tree: WebElement | None) -> WebElement | None:
    found = _find_tree(driver, sel.ACTIVITY_TREE)
    return found or tree


def _scroll_activity_modal(driver: WebDriver) -> None:
    driver.execute_script(
        """
        const modal = document.querySelector('.modal.show .modal-body');
        if (!modal) return;
        modal.scrollTop = modal.scrollHeight;
        """
    )


def _expand_collapsed_parents(
    driver: WebDriver,
    tree: WebElement,
    *,
    max_clicks: int = 30,
) -> int:
    """Expand collapsed q-tree parents (capped — full tree can have 1000+ nodes)."""
    clicks = 0
    parents = tree.find_elements(By.CSS_SELECTOR, sel.Q_TREE_NODE_PARENT)
    for node in parents:
        if clicks >= max_clicks:
            break
        try:
            if node.get_attribute("aria-expanded") == "true":
                continue
            for css in (sel.Q_TREE_ARROW, sel.Q_TREE_HEADER):
                targets = node.find_elements(By.CSS_SELECTOR, css)
                if targets:
                    driver.execute_script(
                        "arguments[0].scrollIntoView({block:'nearest'});"
                        "arguments[0].click();",
                        targets[0],
                    )
                    clicks += 1
                    _sleep(0.2)
                    break
        except Exception:
            continue
    return clicks


def _collect_activity_rows(driver: WebDriver, tree: WebElement) -> list[dict]:
    raw = driver.execute_script(_JS_COLLECT_TREE, tree, sel.MAX_CATEGORY_DEPTH) or []
    collected: dict[str, dict] = {}
    for item in raw:
        path = (item.get("path") or "").strip()
        label = (item.get("label") or "").strip()
        if not path or not label:
            continue
        if path not in collected:
            collected[path] = {"category_code": path, "category_name": label}
    return sorted(collected.values(), key=lambda r: r["category_code"])


def _set_modal_search(driver: WebDriver, element: WebElement, text: str) -> None:
    driver.execute_script(
        """
        const el = arguments[0];
        const v = arguments[1];
        el.focus();
        el.value = v;
        el.dispatchEvent(new Event('input', { bubbles: true }));
        el.dispatchEvent(new Event('change', { bubbles: true }));
        """,
        element,
        text,
    )


def _scrape_activity_via_search(driver: WebDriver, tree: WebElement) -> list[dict]:
    """Use modal quick-search to load filtered branches (41 → 41.20, …)."""
    inputs = driver.find_elements(By.CSS_SELECTOR, sel.MODAL_SEARCH_INPUT)
    if not inputs:
        logger.warning("Activity modal search input not found")
        return []

    collected: dict[str, dict] = {}
    search = inputs[0]
    # Latin section letters + 2-digit OKVED classes (01–99)
    queries: list[str] = [chr(c) for c in range(ord("A"), ord("U") + 1)]
    queries += [f"{i:02}" for i in range(1, 100)]

    for q in queries:
        try:
            _set_modal_search(driver, search, q)
            _sleep(0.45)
            tree = _refind_activity_tree(driver, tree) or tree
            for row in _collect_activity_rows(driver, tree):
                collected[row["category_code"]] = row
        except Exception as exc:
            logger.debug("Activity search %r failed: %s", q, exc)

    try:
        _set_modal_search(driver, search, "")
        _sleep(0.15)
    except Exception:
        pass

    logger.info("Activity search scrape: %d nodes", len(collected))
    return sorted(collected.values(), key=lambda r: r["category_code"])


def _scrape_activity_tree_progressive(driver: WebDriver, tree: WebElement) -> list[dict]:
    """Expand q-tree layer by layer; merge snapshots (handles lazy DOM)."""
    collected: dict[str, dict] = {}

    def absorb() -> int:
        nonlocal tree
        tree = _refind_activity_tree(driver, tree) or tree
        before = len(collected)
        for row in _collect_activity_rows(driver, tree):
            collected[row["category_code"]] = row
        return len(collected) - before

    absorb()
    idle_rounds = 0
    max_rounds = 6

    for round_no in range(max_rounds):
        tree = _refind_activity_tree(driver, tree) or tree
        _scroll_activity_modal(driver)
        clicks = _expand_collapsed_parents(driver, tree)
        _sleep(0.25)
        gained = absorb()

        if gained == 0 and clicks == 0:
            idle_rounds += 1
            if idle_rounds >= 4:
                break
        else:
            idle_rounds = 0

        if round_no % 5 == 4:
            logger.debug("Activity expand round %d: total=%d", round_no + 1, len(collected))

    return sorted(collected.values(), key=lambda r: r["category_code"])


def scrape_activity_tree_modal(
    driver: WebDriver,
    progress: Callable[[int, str], None] | None = None,
) -> list[dict]:
    """Open #activity_tree_modal, expand q-tree, return 3-level paths (F/F/41/F/41.20)."""

    def _emit(pct: int, msg: str) -> None:
        if progress:
            progress(pct, msg)

    _emit(18, "Открытие видов деятельности…")
    open_filter_modal(driver, sel.ACTIVITY_INPUT_VALUE)
    tree = _find_tree(driver, sel.ACTIVITY_TREE)
    if tree is None:
        logger.warning("Activity tree not found")
        close_filter_modal(driver)
        return []

    _emit(30, "Сбор дерева…")
    initial = _collect_activity_rows(driver, tree)
    _emit(50, "Поиск по кодам (01–99, A–U)…")
    via_search = _scrape_activity_via_search(driver, tree)
    rows = merge_category_rows(initial, via_search)
    if _is_shallow_activity_cache(rows):
        _emit(60, "Дораскрытие дерева…")
        _scrape_activity_tree_progressive(driver, tree)
        rows = merge_category_rows(rows, _collect_activity_rows(driver, tree))

    close_filter_modal(driver)
    deep = sum(1 for r in rows if "/" in r.get("category_code", ""))
    logger.info(
        "Activity tree modal: %d nodes (%d nested)",
        len(rows),
        deep,
    )
    return rows


def scrape_region_tree_modal(driver: WebDriver) -> list[dict]:
    """Open region modal, expand districts, collect subjects (checkbox rows)."""
    open_filter_modal(driver, sel.REGION_INPUT_VALUE)
    tree = _find_tree(driver, sel.REGION_TREE)
    if tree is None:
        regions = _scrape_regions_from_modal_body(driver)
        close_filter_modal(driver)
        return regions

    driver.execute_script(_JS_EXPAND_ALL_ARROWS, tree, 12)
    _sleep(0.6)
    driver.execute_script(_JS_EXPAND_ALL_ARROWS, tree, 6)
    _sleep(0.3)

    raw = driver.execute_script(_JS_COLLECT_REGIONS, tree) or []
    regions: list[dict] = []
    seen: set[str] = set()
    for item in raw:
        code = str(item.get("code", "")).strip()
        if not code or code in seen:
            continue
        seen.add(code)
        regions.append(
            {
                "region_code": code,
                "region_name": item.get("name", code),
                "district": item.get("district") or "",
            }
        )

    close_filter_modal(driver)
    regions.sort(key=lambda r: r["region_name"])
    logger.info("Region tree modal: %d regions", len(regions))
    return regions


def _scrape_regions_from_modal_body(driver: WebDriver) -> list[dict]:
    regions: list[dict] = []
    seen: set[str] = set()
    body = driver.find_element(By.CSS_SELECTOR, sel.MODAL_BODY)
    current_district = ""
    for line in body.text.split("\n"):
        line = line.strip()
        if not line:
            continue
        if sel.FEDERAL_DISTRICT_SUFFIX in line.lower():
            current_district = line
            _click_modal_row(driver, line)
            _sleep(0.6)
            continue
        m = sel.REGION_LINE.match(line)
        if m and m.group(1) not in seen:
            seen.add(m.group(1))
            regions.append(
                {
                    "region_code": m.group(1),
                    "region_name": m.group(2).strip(),
                    "district": current_district,
                }
            )
    return regions


def _click_modal_row(driver: WebDriver, text: str) -> None:
    driver.execute_script(
        """
        const target = arguments[0];
        for (const el of document.querySelectorAll('.modal.show .modal-body *')) {
            if ((el.innerText || '').trim() === target) {
                el.scrollIntoView({ block: 'center' });
                el.click();
                return;
            }
        }
        """,
        text,
    )


def select_category_paths(driver: WebDriver, paths: list[str]) -> None:
    if not paths:
        return
    open_filter_modal(driver, sel.ACTIVITY_INPUT_VALUE)
    tree = _find_tree(driver, sel.ACTIVITY_TREE)
    if tree is None:
        close_filter_modal(driver)
        return

    driver.execute_script(_JS_EXPAND_ALL_ARROWS, tree, sel.MAX_CATEGORY_DEPTH * 4)
    _sleep(0.4)

    for path in paths:
        tail = path.split("/")[-1]
        labels_to_try = [tail, path.replace("/", " ")]
        for node in tree.find_elements(By.CSS_SELECTOR, sel.Q_TREE_NODE):
            label = (
                driver.execute_script(
                    """
                    const n = arguments[0];
                    const h = n.querySelector('.q-tree__node-header');
                    if (!h) return '';
                    const c = h.cloneNode(true);
                    c.querySelectorAll('.q-tree__arrow,i,.q-checkbox').forEach(e=>e.remove());
                    return (c.innerText||'').trim();
                    """,
                    node,
                )
                or ""
            )
            if build_child_path("/".join(path.split("/")[:-1]), label) == path or label.startswith(
                tail
            ):
                driver.execute_script(_JS_EXPAND_ALL_ARROWS, node, 3)
        for label in labels_to_try:
            if driver.execute_script(_JS_TOGGLE_CHECKBOX, tree, label):
                _sleep(sel.CHECKBOX_CLICK_SLEEP)
                break

    close_filter_modal(driver)


def select_regions(driver: WebDriver, region_names: list[str]) -> None:
    if not region_names:
        return
    open_filter_modal(driver, sel.REGION_INPUT_VALUE)
    tree = _find_tree(driver, sel.REGION_TREE)
    if tree is None:
        for name in region_names:
            _click_modal_row(driver, name)
            _sleep(sel.CHECKBOX_CLICK_SLEEP)
        close_filter_modal(driver)
        return

    driver.execute_script(_JS_EXPAND_ALL_ARROWS, tree, 12)
    _sleep(0.5)

    for name in region_names:
        if not driver.execute_script(_JS_TOGGLE_CHECKBOX, tree, name):
            m = sel.REGION_LINE.match(name.strip())
            if m:
                driver.execute_script(_JS_TOGGLE_CHECKBOX, tree, f"{m.group(1)} {m.group(2)}")
        _sleep(sel.CHECKBOX_CLICK_SLEEP)

    close_filter_modal(driver)


def wait_for_page_ready(driver: WebDriver) -> None:
    """Wait until advanced search form is usable (modals + filters; no sidebar required)."""
    WebDriverWait(driver, sel.WAIT_TIMEOUT).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, sel.PAGE_MAIN))
    )
    WebDriverWait(driver, sel.WAIT_TIMEOUT).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, sel.FILTER_READONLY_INPUT))
    )


def _find_financial_scope(driver: WebDriver):
    """Financial reporting block: accordion section or inline filter group on main."""
    return driver.execute_script(
        """
        const keys = ['финансов', 'отчётност', 'отчетност'];
        const items = document.querySelectorAll(
            '#select-accordion .accordion-item, main .accordion-item, .accordion-item'
        );
        for (const item of items) {
            const head = (item.querySelector('.accordion-button') || item).innerText || '';
            if (keys.some(k => head.toLowerCase().includes(k))) {
                const btn = item.querySelector('.accordion-button');
                if (btn && btn.getAttribute('aria-expanded') !== 'true') btn.click();
                const body = item.querySelector('.accordion-body, .accordion-collapse');
                if (body) return body;
                return item;
            }
        }
        for (const el of document.querySelectorAll('main .mb-4, main fieldset, main section')) {
            const t = (el.innerText || '').slice(0, 200).toLowerCase();
            if (keys.some(k => t.includes(k)) && t.length < 400) return el;
        }
        return document.querySelector('main') || document.body;
        """
    )


def set_financial_revenue(
    driver: WebDriver,
    min_mln: float,
    max_mln: float,
    *,
    rubles_per_mln: int = 1_000_000,
) -> None:
    """Enable revenue filter toggle and fill От/До (рубли) in financial section."""
    if min_mln <= 0 and max_mln <= 0:
        return

    scope = _find_financial_scope(driver)
    if not scope:
        logger.warning("Financial reporting block not found")
        return

    driver.execute_script(
        """
        const root = arguments[0];
        for (const t of root.querySelectorAll('.q-toggle')) {
            const inner = t.querySelector('.q-toggle__inner');
            const off = inner && inner.classList.contains('q-toggle__inner--falsy');
            if (off || t.getAttribute('aria-checked') !== 'true') {
                t.scrollIntoView({ block: 'center' });
                t.click();
                break;
            }
        }
        """,
        scope,
    )
    _sleep(0.5)

    values: list[str] = []
    if min_mln > 0:
        values.append(str(int(min_mln * rubles_per_mln)))
    if max_mln > 0:
        values.append(str(int(max_mln * rubles_per_mln)))

    filled = driver.execute_script(
        """
        const root = arguments[0];
        const values = arguments[1];
        const inputs = Array.from(root.querySelectorAll(
            'input.q-field__native:not([readonly])'
        )).filter(i => i.offsetParent !== null && !i.disabled);
        const revenueInputs = inputs.filter(i => {
            const ctx = (i.closest('label, .q-field, .mb-4') || {}).innerText || '';
            return /выруч|финансов|revenue/i.test(ctx + (i.placeholder || ''));
        });
        const targets = revenueInputs.length >= values.length
            ? revenueInputs.slice(0, values.length)
            : inputs.slice(0, values.length);
        for (let i = 0; i < values.length && i < targets.length; i++) {
            targets[i].focus();
            targets[i].value = values[i];
            targets[i].dispatchEvent(new Event('input', { bubbles: true }));
        }
        return targets.length;
        """,
        scope,
        values,
    )
    if not filled:
        logger.warning("Could not fill financial revenue inputs in scope")
