#!/usr/bin/env python3
"""Debug activity scrape counts. .venv/bin/python scripts/debug_activity_scrape.py"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from parsers.checko_modals import _is_shallow_activity_cache, scrape_activity_tree_modal
from parsers.selectors import checko as sel
from parsers.webdriver_factory import create_chrome_driver


def main() -> int:
    driver = create_chrome_driver()
    try:
        driver.get(sel.ADVANCED_SEARCH_URL)
        from parsers import checko_modals

        checko_modals.wait_for_page_ready(driver)
        rows = scrape_activity_tree_modal(driver)
        deep = sum(1 for r in rows if "/" in r.get("category_code", ""))
        leaf = sum(1 for r in rows if "." in r.get("category_code", "").split("/")[-1])
        print(f"total={len(rows)} nested={deep} okved_leaves={leaf} shallow={_is_shallow_activity_cache(rows)}")
        samples = [r["category_code"] for r in rows if "/" in r["category_code"]][:12]
        print("samples:", samples)
    finally:
        driver.quit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
