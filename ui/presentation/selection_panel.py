"""Selection panel helpers (presentation only)."""

from __future__ import annotations


def format_category_selection_paths(paths: list[str], *, limit: int = 6) -> str:
    codes = [p.split("/")[-1] for p in paths if p]
    if not codes:
        return _selection_html("—")
    shown = ", ".join(codes[:limit])
    if len(codes) > limit:
        shown += f" (+{len(codes) - limit})"
    return _selection_html(shown)


def format_region_selection_count(count: int) -> str:
    if count <= 0:
        return _selection_html("—")
    return _selection_html(str(count))


def _selection_html(value: str) -> str:
    if value == "—":
        return 'Выбрано: <span style="color: #7A7770;">—</span>'
    return (
        'Выбрано: <span style="color: #A31621; font-weight: 600;">'
        f"{value}</span>"
    )
