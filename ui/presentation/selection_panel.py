"""Selection panel helpers (presentation only)."""

from __future__ import annotations


def format_category_selection_paths(paths: list[str], *, limit: int = 6) -> str:
    codes = [p.split("/")[-1] for p in paths if p]
    if not codes:
        return "Выбрано: —"
    shown = ", ".join(codes[:limit])
    if len(codes) > limit:
        shown += f" (+{len(codes) - limit})"
    return f"Выбрано: {shown}"
