"""Merge category rows from multiple scrape sources."""

from __future__ import annotations


def merge_category_rows(*sources: list[dict]) -> list[dict]:
    """Union by category_code; prefer longer path / longer name on conflict."""
    merged: dict[str, dict] = {}
    for rows in sources:
        for row in rows:
            code = (row.get("category_code") or "").strip()
            if not code:
                continue
            name = (row.get("category_name") or code).strip()
            prev = merged.get(code)
            if prev is None or len(name) > len(prev.get("category_name", "")):
                merged[code] = {"category_code": code, "category_name": name}
    return sorted(merged.values(), key=lambda r: r["category_code"])
