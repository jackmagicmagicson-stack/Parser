#!/usr/bin/env python3
"""Activity scrape via modal q-tree DFS (~5–15 min full run).

  .venv/bin/python scripts/debug_activity_scrape.py
  .venv/bin/python scripts/debug_activity_scrape.py --max-sections 2
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from parsers.checko_modals import _is_shallow_activity_cache, scrape_activity_tree_modal
from parsers.selectors import checko as sel
from parsers.webdriver_factory import create_chrome_driver


def main() -> int:
    parser = argparse.ArgumentParser(description="Debug activity tree DFS scrape")
    parser.add_argument(
        "--max-sections",
        type=int,
        default=None,
        help="Limit top-level sections (A–U) for quick test",
    )
    args = parser.parse_args()

    driver = create_chrome_driver()
    try:
        driver.get(sel.ADVANCED_SEARCH_URL)
        from parsers import checko_modals

        checko_modals.wait_for_page_ready(driver)

        def on_progress(pct: int, msg: str) -> None:
            print(f"[{pct:3d}%] {msg}", flush=True)

        rows = scrape_activity_tree_modal(
            driver,
            progress=on_progress,
            max_sections=args.max_sections,
        )
        deep = sum(1 for r in rows if "/" in r.get("category_code", ""))
        print(f"total={len(rows)} nested={deep} shallow={_is_shallow_activity_cache(rows)}")
        samples = [r["category_code"] for r in rows if "/" in r["category_code"]][:20]
        print("samples:", samples)
    finally:
        driver.quit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
