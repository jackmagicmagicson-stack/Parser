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
from parsers.category_paths import build_child_path, path_tail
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
        return;
    }
    if (district && /область|край|республика|город|АО|округ/i.test(label)) {
        out.push({ code: '', name: label, district });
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

_JS_TOGGLE_NODE_CHECKBOX = """
const node = arguments[0];
if (!node) return false;
const box = node.querySelector('.q-checkbox');
if (box) {
    if (box.getAttribute('aria-checked') !== 'true') {
        box.scrollIntoView({ block: 'center' });
        box.click();
    }
    return true;
}
const header = node.querySelector(':scope > .q-tree__node-header');
if (header) {
    header.scrollIntoView({ block: 'center' });
    header.click();
    return true;
}
return false;
"""

_JS_SELECT_LOCATION_REGION = """
const root = arguments[0];
const districtHint = (arguments[1] || '').toLowerCase().trim();
const variants = (arguments[2] || []).map(v => (v || '').toLowerCase().trim()).filter(Boolean);

function nodeLabel(node) {
    const header = node.querySelector(':scope > .q-tree__node-header');
    if (!header) return '';
    const clone = header.cloneNode(true);
    clone.querySelectorAll('.q-tree__arrow, i, .q-checkbox').forEach(el => el.remove());
    return (clone.innerText || '').trim().replace(/\\s+/g, ' ');
}

function expandNode(node) {
    const header = node.querySelector(':scope > .q-tree__node-header');
    if (!header || header.getAttribute('aria-expanded') === 'true') return;
    const arrow = header.querySelector('.q-tree__arrow');
    (arrow || header).scrollIntoView({ block: 'nearest' });
    (arrow || header).click();
}

function matchesSubject(text) {
    const low = (text || '').toLowerCase();
    if (!low) return false;
    return variants.some(v => {
        if (!v) return false;
        if (low === v || low.startsWith(v + ' ') || low.endsWith(' ' + v)) return true;
        if (low.includes(v)) return true;
        return false;
    });
}

const districts = root.querySelectorAll(':scope > .q-tree__node');
for (const dNode of districts) {
    const dLabel = nodeLabel(dNode);
    if (!/федеральный округ/i.test(dLabel)) continue;
    if (districtHint && !dLabel.toLowerCase().includes(districtHint)) continue;
    expandNode(dNode);
    const wrap = dNode.querySelector(
        ':scope > .q-tree__node-collapsible > .q-tree__children, :scope > .q-tree__children'
    );
    if (!wrap) continue;
    for (const child of wrap.querySelectorAll(':scope > .q-tree__node')) {
        const cLabel = nodeLabel(child);
        if (!matchesSubject(cLabel)) continue;
        const box = child.querySelector('.q-checkbox');
        if (box) {
            if (box.getAttribute('aria-checked') !== 'true') {
                box.scrollIntoView({ block: 'center' });
                box.click();
            }
            return { ok: true, district: dLabel, subject: cLabel };
        }
    }
}
return { ok: false };
"""

_JS_COLLECT_LOCATION_BY_DISTRICTS = """
const root = arguments[0];
const out = [];

function nodeLabel(node) {
    const header = node.querySelector(':scope > .q-tree__node-header');
    if (!header) return '';
    const clone = header.cloneNode(true);
    clone.querySelectorAll('.q-tree__arrow, i, .q-checkbox').forEach(el => el.remove());
    return (clone.innerText || '').trim().replace(/\\s+/g, ' ');
}

function expandNode(node) {
    const header = node.querySelector(':scope > .q-tree__node-header');
    if (!header || header.getAttribute('aria-expanded') === 'true') return;
    const arrow = header.querySelector('.q-tree__arrow');
    (arrow || header).scrollIntoView({ block: 'nearest' });
    (arrow || header).click();
}

const roots = root.querySelectorAll(':scope > .q-tree__node');
for (const dNode of roots) {
    const dLabel = nodeLabel(dNode);
    if (!dLabel) continue;
    expandNode(dNode);
    const wrap = dNode.querySelector(
        ':scope > .q-tree__node-collapsible > .q-tree__children, :scope > .q-tree__children'
    );
    if (!wrap) continue;
    for (const child of wrap.querySelectorAll(':scope > .q-tree__node')) {
        const cLabel = nodeLabel(child);
        if (!cLabel) continue;
        const m = cLabel.match(/^(\\d{2})\\s+(.+)$/);
        if (m) {
            out.push({ code: m[1], name: m[2].trim(), district: dLabel });
        } else {
            out.push({ code: '', name: cLabel, district: dLabel });
        }
    }
}
return out;
"""

_JS_COLLECT_DISTRICT_CHILDREN = """
const node = arguments[0];
const district = arguments[1];
const out = [];
function nodeLabel(n) {
    const header = n.querySelector(':scope > .q-tree__node-header');
    if (!header) return '';
    const clone = header.cloneNode(true);
    clone.querySelectorAll('.q-tree__arrow, i, .q-checkbox').forEach(el => el.remove());
    return (clone.innerText || '').trim().replace(/\\s+/g, ' ');
}
const wrap = node.querySelector(
    ':scope > .q-tree__node-collapsible > .q-tree__children, :scope > .q-tree__children'
);
if (!wrap) return out;
wrap.querySelectorAll(':scope > .q-tree__node').forEach(child => {
    const cLabel = nodeLabel(child);
    if (!cLabel) return;
    const m = cLabel.match(/^(\\d{2})\\s+(.+)$/);
    if (m) out.push({ code: m[1], name: m[2].trim(), district });
    else out.push({ code: '', name: cLabel, district });
});
return out;
"""

_JS_FILL_REVENUE_RANGE = """
const root = arguments[0];
const minVal = arguments[1];
const maxVal = arguments[2];
let fromInput = null;
let toInput = null;
const fields = root.querySelectorAll('.q-field');
fields.forEach(field => {
    const label = (field.innerText || '').toLowerCase();
    const inp = field.querySelector('input.q-field__native:not([readonly])');
    if (!inp || inp.offsetParent === null) return;
    if (/\\bот\\b/.test(label) && !/\\bдо\\b/.test(label.split('до')[0])) fromInput = inp;
    if (/\\bдо\\b/.test(label)) toInput = inp;
});
if (!fromInput || !toInput) {
    const inputs = Array.from(root.querySelectorAll(
        'input.q-field__native:not([readonly])'
    )).filter(i => i.offsetParent !== null && !i.disabled);
    const rev = inputs.filter(i => {
        const ctx = (i.closest('.q-field, label, .mb-4') || {}).innerText || '';
        return /выруч|финансов|revenue/i.test(ctx);
    });
    if (rev.length >= 2) {
        fromInput = rev[0];
        toInput = rev[1];
    } else if (rev.length === 1 && !fromInput) {
        fromInput = rev[0];
    }
}
function setVal(inp, v) {
    if (!inp || v === null || v === undefined || v === '') return;
    inp.focus();
    inp.value = String(v);
    inp.dispatchEvent(new Event('input', { bubbles: true }));
    inp.dispatchEvent(new Event('change', { bubbles: true }));
}
setVal(fromInput, minVal);
setVal(toInput, maxVal);
return { from: !!fromInput, to: !!toInput };
"""

_JS_EXPAND_LOCATION_SEARCH_PARENT = """
const root = arguments[0];
for (const node of root.querySelectorAll('.q-tree__node--parent')) {
    const header = node.querySelector(':scope > .q-tree__node-header');
    if (!header || header.offsetParent === null) continue;
    if (header.getAttribute('aria-expanded') !== 'true') {
        const arrow = header.querySelector('.q-tree__arrow');
        (arrow || header).scrollIntoView({ block: 'nearest' });
        (arrow || header).click();
        return true;
    }
}
return false;
"""

_JS_TOGGLE_LOCATION_SUBJECT = """
const root = arguments[0];
const variants = (arguments[1] || []).map(v => (v || '').toLowerCase().trim()).filter(Boolean);
function matches(text) {
    const low = (text || '').toLowerCase().trim();
    if (!low) return false;
    return variants.some(v => low === v || low.includes(v) || v.includes(low));
}
for (const node of root.querySelectorAll('.q-tree__node--child, .q-tree__node')) {
    const header = node.querySelector(':scope > .q-tree__node-header');
    if (!header || header.offsetParent === null) continue;
    const clone = header.cloneNode(true);
    clone.querySelectorAll('.q-tree__arrow, i, .q-checkbox').forEach(el => el.remove());
    const label = (clone.innerText || '').trim().replace(/\\s+/g, ' ');
    if (!matches(label)) continue;
    const box = node.querySelector('.q-checkbox');
    if (box) {
        if (box.getAttribute('aria-checked') !== 'true') {
            box.scrollIntoView({ block: 'center' });
            box.click();
        }
        return true;
    }
}
return false;
"""

_JS_FILL_REVENUE_ACCORDION = """
const minVal = arguments[0];
const maxVal = arguments[1];
for (const btn of document.querySelectorAll('#select-accordion .accordion-button')) {
    if (!/финансов/i.test((btn.innerText || '').toLowerCase())) continue;
    if (btn.getAttribute('aria-expanded') !== 'true') {
        btn.scrollIntoView({ block: 'center' });
        btn.click();
    }
    break;
}
const body = document.querySelector('#flush-collapse-5 .accordion-body');
if (!body) return { ok: false, from: false, to: false };
const toggle = body.querySelector('div.mb-2 .q-toggle');
if (toggle) {
    const inner = toggle.querySelector('.q-toggle__inner--falsy, .q-toggle__inner');
    if (!inner || inner.classList.contains('q-toggle__inner--falsy')) {
        toggle.scrollIntoView({ block: 'center' });
        toggle.click();
    }
}
const revenueRow = body.querySelector('div.mb-4');
const inputs = revenueRow
    ? Array.from(revenueRow.querySelectorAll('input.q-field__native')).filter(i => i.offsetParent !== null)
    : [];
function setVal(inp, v) {
    if (!inp || v === null || v === undefined || v === '') return;
    const field = inp.closest('.q-field');
    if (field && field.classList.contains('q-field--disabled')) {
        field.classList.remove('q-field--disabled');
    }
    inp.focus();
    inp.removeAttribute('disabled');
    inp.value = String(v);
    inp.dispatchEvent(new Event('input', { bubbles: true }));
    inp.dispatchEvent(new Event('change', { bubbles: true }));
}
if (inputs.length >= 1) setVal(inputs[0], minVal);
if (inputs.length >= 2) setVal(inputs[1], maxVal);
return { ok: true, from: inputs.length >= 1, to: inputs.length >= 2 };
"""

_JS_NODE_META = """
const node = arguments[0];
const header = node.querySelector(':scope > .q-tree__node-header');
if (!header) return null;
const clone = header.cloneNode(true);
clone.querySelectorAll('.q-tree__arrow, i, .q-checkbox').forEach(el => el.remove());
const label = (clone.innerText || '').trim().replace(/\\s+/g, ' ');
const expanded = header.getAttribute('aria-expanded') === 'true';
const isParent = node.classList.contains('q-tree__node--parent');
return { label, expanded, isParent };
"""

_JS_EXPAND_NODE = """
const node = arguments[0];
const header = node.querySelector(':scope > .q-tree__node-header');
if (!header) return false;
if (header.getAttribute('aria-expanded') === 'true') return false;
const arrow = header.querySelector('.q-tree__arrow');
const target = arrow || header;
target.scrollIntoView({ block: 'nearest' });
target.click();
return true;
"""

_JS_CHILD_COUNT = """
const node = arguments[0];
const wrap = node.querySelector(
    ':scope > .q-tree__node-collapsible > .q-tree__children, :scope > .q-tree__children'
);
if (!wrap) return 0;
return wrap.querySelectorAll(':scope > .q-tree__node').length;
"""

_JS_GET_NODE_BY_INDICES = """
const root = arguments[0];
const indices = arguments[1];
if (!indices || !indices.length) return null;
let current = null;
for (let d = 0; d < indices.length; d++) {
    let children;
    if (d === 0) {
        children = root.querySelectorAll(':scope > .q-tree__node');
    } else {
        const wrap = current.querySelector(
            ':scope > .q-tree__node-collapsible > .q-tree__children, :scope > .q-tree__children'
        );
        if (!wrap) return null;
        children = wrap.querySelectorAll(':scope > .q-tree__node');
    }
    const idx = indices[d];
    if (idx < 0 || idx >= children.length) return null;
    current = children[idx];
}
return current;
"""

_JS_ROOT_CHILD_COUNT = """
const root = arguments[0];
return root.querySelectorAll(':scope > .q-tree__node').length;
"""

_JS_FIND_NODE_BY_SEGMENT = """
const root = arguments[0];
const segment = (arguments[1] || '').toLowerCase().trim();
if (!segment) return null;
for (const node of root.querySelectorAll('.q-tree__node')) {
    const header = node.querySelector(':scope > .q-tree__node-header');
    if (!header) continue;
    const clone = header.cloneNode(true);
    clone.querySelectorAll('.q-tree__arrow, i, .q-checkbox').forEach(el => el.remove());
    const label = (clone.innerText || '').trim().replace(/\\s+/g, ' ');
    const low = label.toLowerCase();
    if (low === segment || low.startsWith(segment + ' ') || low.includes(' ' + segment + ' ')) {
        return node;
    }
}
return null;
"""


def _sleep(sec: float | None = None) -> None:
    time.sleep(sec if sec is not None else sel.TREE_EXPAND_SLEEP)


def open_filter_modal(driver: WebDriver, value_substr: str) -> None:
    if sel.ACTIVITY_INPUT_VALUE in value_substr.lower():
        for inp in driver.find_elements(By.CSS_SELECTOR, sel.ACTIVITY_SELECT_INPUT):
            driver.execute_script("arguments[0].click();", inp)
            WebDriverWait(driver, sel.WAIT_TIMEOUT).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, sel.MODAL_SHOW))
            )
            _sleep(sel.MODAL_WAIT)
            return

    if sel.REGION_INPUT_VALUE in value_substr.lower():
        for inp in driver.find_elements(By.CSS_SELECTOR, sel.LOCATION_SELECT_INPUT):
            driver.execute_script("arguments[0].click();", inp)
            WebDriverWait(driver, sel.WAIT_TIMEOUT).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, sel.MODAL_SHOW))
            )
            _sleep(sel.MODAL_WAIT)
            return
        for inp in driver.find_elements(By.CSS_SELECTOR, sel.REGION_SELECT_INPUT):
            driver.execute_script("arguments[0].click();", inp)
            WebDriverWait(driver, sel.WAIT_TIMEOUT).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, sel.MODAL_SHOW))
            )
            _sleep(sel.MODAL_WAIT)
            return

    for inp in driver.find_elements(By.CSS_SELECTOR, "input.q-field__native[readonly]"):
        if value_substr in (inp.get_attribute("value") or "").lower():
            driver.execute_script("arguments[0].click();", inp)
            WebDriverWait(driver, sel.WAIT_TIMEOUT).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, sel.MODAL_SHOW))
            )
            _sleep(sel.MODAL_WAIT)
            return
    raise TimeoutException(f"Не найдено поле фильтра: {value_substr}")


def close_location_modal(driver: WebDriver) -> None:
    """Confirm region selection — «Готово» in #location_tree_modal."""
    clicked = driver.execute_script(
        """
        const root = document.querySelector('#location_tree_modal');
        if (!root) return false;
        for (const btn of root.querySelectorAll('button.q-btn')) {
            const t = (btn.innerText || '').trim();
            if (t === 'Готово' || t.includes('Готово')) {
                btn.scrollIntoView({ block: 'center' });
                btn.click();
                return true;
            }
        }
        return false;
        """
    )
    if not clicked:
        close_filter_modal(driver)
    else:
        _sleep(0.5)


def close_filter_modal(driver: WebDriver) -> None:
    if driver.find_elements(By.CSS_SELECTOR, sel.LOCATION_MODAL_SHOW):
        close_location_modal(driver)
        return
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


class _ActivityDfsState:
    """Mutable counters for DFS scrape (limits + progress)."""

    __slots__ = (
        "collected",
        "expand_clicks",
        "max_expand",
        "max_nodes",
        "progress",
        "root_total",
        "roots_done",
    )

    def __init__(
        self,
        *,
        progress: Callable[[int, str], None] | None,
        max_expand: int,
        max_nodes: int,
    ) -> None:
        self.collected: dict[str, dict] = {}
        self.expand_clicks = 0
        self.max_expand = max_expand
        self.max_nodes = max_nodes
        self.progress = progress
        self.root_total = 0
        self.roots_done = 0

    def limit_reached(self) -> bool:
        return (
            self.expand_clicks >= self.max_expand
            or len(self.collected) >= self.max_nodes
        )

    def record_row(self, path: str, label: str) -> None:
        if path and path not in self.collected:
            self.collected[path] = {
                "category_code": path,
                "category_name": label,
            }


def _activity_path_from_label(parent_path: str, label: str) -> str | None:
    return build_child_path(parent_path, label)


def _region_storage_code(code: str, name: str) -> str:
    """Stable region_code for SQLite (NN or full name when code absent on site)."""
    code = code.strip()
    name = name.strip()
    if code and code.isdigit() and len(code) == 2:
        return code
    if code:
        return code
    return name


def _parse_region_scrape_rows(raw: list[dict]) -> list[dict]:
    regions: list[dict] = []
    seen: set[str] = set()
    for item in raw:
        name = str(item.get("name", "")).strip()
        if not name:
            continue
        code = _region_storage_code(str(item.get("code", "")).strip(), name)
        if code in seen:
            continue
        seen.add(code)
        regions.append(
            {
                "region_code": code,
                "region_name": name,
                "district": str(item.get("district", "")).strip(),
            }
        )
    return regions


def _district_search_hint(district: str) -> str:
    """Short hint to match federal district header (e.g. «южн» for Южный ФО)."""
    text = district.lower().replace("федеральный округ", "").strip()
    return text.split()[0] if text else ""


def _region_match_variants(label: str, *, spec: dict | None = None) -> list[str]:
    """Build search strings for location-tree subject (e.g. «Волгоградская область»)."""
    text = label.strip()
    if not text:
        return []
    variants: list[str] = []
    seen: set[str] = set()

    def add(v: str) -> None:
        v = v.strip()
        if v and v.lower() not in seen:
            seen.add(v.lower())
            variants.append(v)

    if spec:
        name = str(spec.get("region_name", "")).strip()
        code = str(spec.get("region_code", "")).strip()
        if name:
            add(name)
        if code and name:
            add(f"{code} {name}")
        if code:
            add(code)

    add(text)
    m = sel.REGION_LINE.match(text)
    if m:
        add(f"{m.group(1)} {m.group(2)}")
        add(m.group(2))
        add(m.group(1))
    elif " " in text:
        code, _, name = text.partition(" ")
        if code.isdigit():
            add(f"{code} {name}")
            add(name)
            add(code)
    return variants


def _select_location_region(
    driver: WebDriver,
    tree: WebElement,
    variants: list[str],
    district: str = "",
) -> bool:
    hint = _district_search_hint(district)
    result = driver.execute_script(
        _JS_SELECT_LOCATION_REGION, tree, hint, variants
    ) or {}
    if result.get("ok"):
        return True
    if hint:
        result = driver.execute_script(
            _JS_SELECT_LOCATION_REGION, tree, "", variants
        ) or {}
        return bool(result.get("ok"))
    return False


def _region_search_queries(name: str, spec: dict | None = None) -> list[str]:
    """Queries for location modal «Быстрый поиск» (e.g. Волгоградская область)."""
    queries: list[str] = []
    seen: set[str] = set()

    def add(q: str) -> None:
        q = q.strip()
        if q and q.lower() not in seen:
            seen.add(q.lower())
            queries.append(q)

    for v in _region_match_variants(name, spec=spec):
        add(v)
        low = v.lower()
        if "область" in low:
            add(v.replace(" область", "").replace(" Область", ""))
        if "республика" in low:
            add(v.split()[0] if v.split() else v)

    return queries


def _find_location_modal_search(driver: WebDriver) -> WebElement | None:
    found = driver.find_elements(By.CSS_SELECTOR, sel.LOCATION_MODAL_SEARCH)
    return found[0] if found else None


def _select_region_via_search(
    driver: WebDriver,
    tree: WebElement,
    search: WebElement,
    name: str,
    spec: dict | None,
) -> bool:
    variants = _region_match_variants(name, spec=spec)
    for query in _region_search_queries(name, spec=spec):
        _set_modal_search(driver, search, query)
        _sleep(0.4)
        tree = _find_tree(driver, sel.REGION_TREE) or tree
        driver.execute_script(_JS_EXPAND_LOCATION_SEARCH_PARENT, tree)
        _sleep(0.3)
        if driver.execute_script(_JS_TOGGLE_LOCATION_SUBJECT, tree, variants):
            return True
    return False


def _toggle_region_in_tree(driver: WebDriver, tree: WebElement, variants: list[str]) -> bool:
    for variant in variants:
        if driver.execute_script(_JS_TOGGLE_CHECKBOX, tree, variant):
            return True
    return False


def _expand_region_tree_for_selection(driver: WebDriver, tree: WebElement, rounds: int = 6) -> None:
    for _ in range(rounds):
        clicks = driver.execute_script(_JS_EXPAND_ALL_ARROWS, tree, 1)
        if not clicks:
            break
        _sleep(0.35)


def _get_activity_node(
    driver: WebDriver, tree: WebElement, indices: list[int]
) -> WebElement | None:
    return driver.execute_script(_JS_GET_NODE_BY_INDICES, tree, indices)


def _node_meta(driver: WebDriver, node: WebElement) -> dict | None:
    return driver.execute_script(_JS_NODE_META, node) or None


def _expand_activity_node(driver: WebDriver, node: WebElement) -> bool:
    return bool(driver.execute_script(_JS_EXPAND_NODE, node))


def _child_count(driver: WebDriver, node: WebElement) -> int:
    return int(driver.execute_script(_JS_CHILD_COUNT, node) or 0)


def _wait_for_children(driver: WebDriver, node: WebElement, attempts: int = 12) -> bool:
    for _ in range(attempts):
        if _child_count(driver, node) > 0:
            return True
        _sleep(0.25)
    return False


def _walk_activity_indices(
    driver: WebDriver,
    tree: WebElement,
    indices: list[int],
    parent_path: str,
    depth: int,
    state: _ActivityDfsState,
) -> None:
    if state.limit_reached() or depth > sel.MAX_CATEGORY_DEPTH:
        return

    tree = _refind_activity_tree(driver, tree) or tree
    node = _get_activity_node(driver, tree, indices)
    if node is None:
        return

    meta = _node_meta(driver, node)
    if not meta or not meta.get("label"):
        return

    label = str(meta["label"])
    path = _activity_path_from_label(parent_path, label)
    if not path:
        return

    if depth == 1 and state.root_total == 0:
        state.root_total = int(
            driver.execute_script(_JS_ROOT_CHILD_COUNT, tree) or 0
        )

    state.record_row(path, label)

    if depth == 1 and state.progress:
        state.roots_done += 1
        pct = 25 + int(50 * state.roots_done / max(state.root_total, 1))
        state.progress(pct, f"Раскрытие: {path} ({state.roots_done}/{state.root_total})…")

    is_parent = bool(meta.get("isParent"))
    if not is_parent or depth >= sel.MAX_CATEGORY_DEPTH:
        return

    if not meta.get("expanded"):
        if state.expand_clicks >= state.max_expand:
            return
        if _expand_activity_node(driver, node):
            state.expand_clicks += 1
            _wait_for_children(driver, node)
        tree = _refind_activity_tree(driver, tree) or tree
        node = _get_activity_node(driver, tree, indices)
        if node is None:
            return

    tree = _refind_activity_tree(driver, tree) or tree
    for row in _collect_activity_rows(driver, tree):
        state.collected[row["category_code"]] = row

    tree = _refind_activity_tree(driver, tree) or tree
    node = _get_activity_node(driver, tree, indices)
    if node is None:
        return

    count = _child_count(driver, node)
    for child_idx in range(count):
        if state.limit_reached():
            break
        _walk_activity_indices(
            driver,
            tree,
            indices + [child_idx],
            path,
            depth + 1,
            state,
        )


def _scrape_activity_via_tree_expand(
    driver: WebDriver,
    tree: WebElement,
    progress: Callable[[int, str], None] | None = None,
    *,
    max_sections: int | None = None,
) -> list[dict]:
    """DFS: expand one parent at a time via .q-tree__arrow (no global expand-all)."""
    state = _ActivityDfsState(
        progress=progress,
        max_expand=sel.MAX_ACTIVITY_EXPAND_CLICKS,
        max_nodes=sel.MAX_ACTIVITY_NODES,
    )

    tree = _refind_activity_tree(driver, tree) or tree
    root_count = int(driver.execute_script(_JS_ROOT_CHILD_COUNT, tree) or 0)
    state.root_total = root_count

    for root_idx in range(root_count):
        if state.limit_reached():
            break
        if max_sections is not None and root_idx >= max_sections:
            break
        _walk_activity_indices(driver, tree, [root_idx], "", 1, state)

    if state.limit_reached():
        logger.warning(
            "Activity DFS stopped at limits: expands=%d nodes=%d",
            state.expand_clicks,
            len(state.collected),
        )

    logger.info(
        "Activity DFS scrape: %d nodes, %d expand clicks",
        len(state.collected),
        state.expand_clicks,
    )
    return sorted(state.collected.values(), key=lambda r: r["category_code"])


def _expand_activity_path_segments(
    driver: WebDriver,
    tree: WebElement,
    segments: list[str],
) -> WebElement | None:
    """Expand ancestors for path segments; return node for last segment if found."""
    if not segments:
        return None

    tree = _refind_activity_tree(driver, tree) or tree
    node: WebElement | None = None
    for i, segment in enumerate(segments):
        tree = _refind_activity_tree(driver, tree) or tree
        node = driver.execute_script(_JS_FIND_NODE_BY_SEGMENT, tree, segment)
        if node is None:
            return None
        if i < len(segments) - 1:
            meta = _node_meta(driver, node)
            if meta and meta.get("isParent") and not meta.get("expanded"):
                _expand_activity_node(driver, node)
                _sleep()

    return node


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


def _activity_search_queries() -> list[str]:
    """Fixed list — no loops over the whole q-tree in the browser."""
    queries = [f"{i:02}" for i in range(1, 100)]
    queries.extend(chr(c) for c in range(ord("A"), ord("U") + 1))
    return queries


def _scrape_activity_via_search(
    driver: WebDriver,
    tree: WebElement,
    progress: Callable[[int, str], None] | None = None,
) -> list[dict]:
    """Load branches via modal quick-search only (no accordion/tree expand loops)."""
    inputs = driver.find_elements(By.CSS_SELECTOR, sel.MODAL_SEARCH_INPUT)
    if not inputs:
        logger.warning("Activity modal search input not found")
        return []

    collected: dict[str, dict] = {}
    search = inputs[0]
    queries = _activity_search_queries()
    total = len(queries)

    for idx, q in enumerate(queries):
        if progress and idx % 10 == 0:
            pct = 25 + int(55 * idx / max(total, 1))
            progress(pct, f"Поиск видов деятельности… ({idx + 1}/{total})")
        try:
            _set_modal_search(driver, search, q)
            _sleep(0.35)
            tree = _refind_activity_tree(driver, tree) or tree
            for row in _collect_activity_rows(driver, tree):
                collected[row["category_code"]] = row
        except Exception as exc:
            logger.debug("Activity search %r failed: %s", q, exc)

    try:
        _set_modal_search(driver, search, "")
        _sleep(0.1)
    except Exception:
        pass

    logger.info("Activity search scrape: %d nodes", len(collected))
    return sorted(collected.values(), key=lambda r: r["category_code"])


def scrape_activity_tree_modal(
    driver: WebDriver,
    progress: Callable[[int, str], None] | None = None,
    *,
    max_sections: int | None = None,
) -> list[dict]:
    """Open #activity_tree_modal, DFS expand via .q-tree__arrow (search as fallback)."""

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

    rows = _scrape_activity_via_tree_expand(
        driver, tree, progress=_emit, max_sections=max_sections
    )
    if _is_shallow_activity_cache(rows):
        _emit(78, "Дополнение через быстрый поиск…")
        search_rows = _scrape_activity_via_search(driver, tree, progress=_emit)
        rows = merge_category_rows(rows, search_rows)

    close_filter_modal(driver)
    deep = sum(1 for r in rows if "/" in r.get("category_code", ""))
    logger.info(
        "Activity tree modal: %d nodes (%d nested)",
        len(rows),
        deep,
    )
    return rows


def scrape_region_tree_modal(
    driver: WebDriver,
    progress: Callable[[int, str], None] | None = None,
) -> list[dict]:
    """Open #location_tree_modal, expand each root node (ФО), collect all subjects."""
    if progress:
        progress(52, "Открытие регионов…")
    open_filter_modal(driver, sel.REGION_INPUT_VALUE)
    tree = _find_tree(driver, sel.REGION_TREE)
    if tree is None:
        regions = _scrape_regions_from_modal_body(driver)
        close_filter_modal(driver)
        return regions

    root_count = int(driver.execute_script(_JS_ROOT_CHILD_COUNT, tree) or 0)
    collected: dict[str, dict] = {}

    for idx in range(root_count):
        if progress:
            pct = 55 + int(40 * idx / max(root_count, 1))
            progress(pct, f"Регионы: округ {idx + 1}/{root_count}…")
        tree = _find_tree(driver, sel.REGION_TREE) or tree
        district_node = _get_activity_node(driver, tree, [idx])
        if district_node is None:
            continue
        if _expand_activity_node(driver, district_node):
            _wait_for_children(driver, district_node)
        tree = _find_tree(driver, sel.REGION_TREE) or tree
        district_node = _get_activity_node(driver, tree, [idx])
        if district_node is None:
            continue
        meta = _node_meta(driver, district_node) or {}
        district_label = str(meta.get("label", "")).strip()
        raw = (
            driver.execute_script(
                _JS_COLLECT_DISTRICT_CHILDREN, district_node, district_label
            )
            or []
        )
        for row in _parse_region_scrape_rows(raw):
            collected[row["region_code"]] = row

    if len(collected) < 20:
        driver.execute_script(_JS_EXPAND_ALL_ARROWS, tree, 8)
        _sleep(0.6)
        tree = _find_tree(driver, sel.REGION_TREE) or tree
        for row in _parse_region_scrape_rows(
            driver.execute_script(_JS_COLLECT_LOCATION_BY_DISTRICTS, tree) or []
        ):
            collected[row["region_code"]] = row
        if len(collected) < 20:
            for row in _parse_region_scrape_rows(
                driver.execute_script(_JS_COLLECT_REGIONS, tree) or []
            ):
                collected[row["region_code"]] = row

    close_location_modal(driver)
    regions = sorted(collected.values(), key=lambda r: r["region_name"])
    logger.info("Location tree modal: %d regions", len(regions))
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
    """Expand path ancestors in q-tree, then toggle checkbox (search as fallback)."""
    if not paths:
        return
    open_filter_modal(driver, sel.ACTIVITY_INPUT_VALUE)
    tree = _find_tree(driver, sel.ACTIVITY_TREE)
    if tree is None:
        logger.warning("Activity tree not found for selection")
        close_filter_modal(driver)
        return

    search_inputs = driver.find_elements(By.CSS_SELECTOR, sel.MODAL_SEARCH_INPUT)
    search = search_inputs[0] if search_inputs else None

    for path in paths:
        segments = [s for s in path.split("/") if s]
        tail = path_tail(path)
        tree = _refind_activity_tree(driver, tree) or tree
        node = _expand_activity_path_segments(driver, tree, segments)
        toggled = False
        if node is not None:
            toggled = bool(driver.execute_script(_JS_TOGGLE_NODE_CHECKBOX, node))
        if not toggled and node is not None:
            meta = _node_meta(driver, node)
            label = (meta or {}).get("label") or tail
            toggled = bool(
                driver.execute_script(_JS_TOGGLE_CHECKBOX, tree, label)
                or driver.execute_script(_JS_TOGGLE_CHECKBOX, tree, tail)
            )
        if not toggled and search:
            for q in (tail, path.replace("/", " "), path):
                if not q:
                    continue
                _set_modal_search(driver, search, q)
                _sleep(0.3)
                tree = _refind_activity_tree(driver, tree) or tree
                node = driver.execute_script(_JS_FIND_NODE_BY_SEGMENT, tree, tail)
                if node and driver.execute_script(_JS_TOGGLE_NODE_CHECKBOX, node):
                    toggled = True
                    break
                if driver.execute_script(_JS_TOGGLE_CHECKBOX, tree, tail):
                    toggled = True
                    break
        elif not toggled:
            toggled = bool(driver.execute_script(_JS_TOGGLE_CHECKBOX, tree, tail))
        if not toggled:
            logger.warning("Activity checkbox not toggled for path %s", path)
        _sleep(sel.CHECKBOX_CLICK_SLEEP)

    if search:
        try:
            _set_modal_search(driver, search, "")
        except Exception:
            pass

    close_filter_modal(driver)


def select_regions(
    driver: WebDriver,
    region_names: list[str],
    region_specs: list[dict] | None = None,
) -> None:
    """#location_tree_modal: быстрый поиск → стрелка → чекбокс → «Готово»."""
    if not region_names:
        return

    specs_by_label: dict[str, dict] = {}
    for spec in region_specs or []:
        rname = str(spec.get("region_name", "")).strip()
        code = str(spec.get("region_code", "")).strip()
        if rname:
            specs_by_label[rname] = spec
            specs_by_label[f"{code} {rname}".strip()] = spec

    open_filter_modal(driver, sel.REGION_INPUT_VALUE)
    tree = _find_tree(driver, sel.REGION_TREE)
    if tree is None:
        logger.warning("Location tree not found in #location_tree_modal")
        close_filter_modal(driver)
        return

    search = _find_location_modal_search(driver)
    selected_count = 0

    for name in region_names:
        spec = specs_by_label.get(name) or specs_by_label.get(name.strip())
        district = str((spec or {}).get("district", "")).strip()
        variants = _region_match_variants(name, spec=spec)
        tree = _find_tree(driver, sel.REGION_TREE) or tree
        toggled = False

        if search:
            toggled = _select_region_via_search(driver, tree, search, name, spec)
            try:
                _set_modal_search(driver, search, "")
                _sleep(0.1)
            except Exception:
                pass

        if not toggled and not _select_location_region(driver, tree, variants, district):
            _expand_region_tree_for_selection(driver, tree, rounds=2)
            tree = _find_tree(driver, sel.REGION_TREE) or tree
            toggled = _select_location_region(driver, tree, variants, district)

        if toggled:
            selected_count += 1
        else:
            logger.warning(
                "Location checkbox not toggled for %r (district=%r)",
                name,
                district,
            )
        _sleep(sel.CHECKBOX_CLICK_SLEEP)

    logger.info(
        "Regions selected in modal: %d / %d",
        selected_count,
        len(region_names),
    )
    close_location_modal(driver)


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


def _revenue_mln_to_rubles_str(value_mln: float, rubles_per_mln: int) -> str:
    """GUI: млн руб. → значение для полей checko (1 → 1000000, 10 → 10000000)."""
    if value_mln <= 0:
        return ""
    return str(int(round(value_mln * rubles_per_mln)))


def set_financial_revenue(
    driver: WebDriver,
    min_mln: float,
    max_mln: float,
    *,
    rubles_per_mln: int = 1_000_000,
) -> None:
    """#flush-collapse-5: toggle → От/До; ввод в рублях (млн из GUI × 1_000_000)."""
    if min_mln <= 0 and max_mln <= 0:
        return

    min_rub = _revenue_mln_to_rubles_str(min_mln, rubles_per_mln)
    max_rub = _revenue_mln_to_rubles_str(max_mln, rubles_per_mln)

    _sleep(0.2)
    filled = driver.execute_script(_JS_FILL_REVENUE_ACCORDION, min_rub, max_rub) or {}
    _sleep(0.3)

    if not filled.get("from") and min_mln > 0:
        logger.warning(
            "Revenue «От» not filled (min=%s mln → %s rub)",
            min_mln,
            min_rub,
        )
    if not filled.get("to") and max_mln > 0:
        logger.warning(
            "Revenue «До» not filled (max=%s mln → %s rub)",
            max_mln,
            max_rub,
        )
