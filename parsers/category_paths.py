"""OKVED path helpers for matching GUI selection to scraped/site data."""

from __future__ import annotations

from parsers.selectors.checko import CATEGORY_TOP_LINE, OKVED_CODE_IN_TEXT


def _is_descendant(parent: str, child: str) -> bool:
    """True if child is a deeper OKVED path under parent (slash or dotted segment)."""
    return child != parent and (
        child.startswith(f"{parent}/") or child.startswith(f"{parent}.")
    )


def leaf_paths(all_codes: list[str]) -> set[str]:
    """Paths with no descendant in the same code list."""
    codes = sorted(set(all_codes))
    leaves: set[str] = set()
    for code in codes:
        if any(_is_descendant(code, other) for other in codes):
            continue
        leaves.add(code)
    return leaves


def path_tail(path: str) -> str:
    return path.split("/")[-1] if path else ""


def path_matches_selection(activity_text: str, selected_paths: list[str]) -> bool:
    """True if activity line matches any selected category path (code or name)."""
    if not selected_paths:
        return True
    low = activity_text.lower().strip()
    for path in selected_paths:
        if not path:
            continue
        tail = path_tail(path).lower()
        if tail and (
            low.startswith(tail + " ")
            or low.startswith(tail + ".")
            or f" {tail} " in f" {low} "
        ):
            return True
        if path.lower() in low:
            return True
        parts = path.split("/")
        if len(parts) >= 2 and parts[-1].lower() in low:
            return True
    return False


def build_child_path(parent: str, line_text: str) -> str | None:
    """Derive hierarchical category_code from parent path and checkbox label."""
    text = line_text.strip()
    if not text:
        return None
    m_top = CATEGORY_TOP_LINE.match(text)
    if m_top and not parent:
        return m_top.group(1)
    m_code = OKVED_CODE_IN_TEXT.search(text)
    if m_code:
        code = m_code.group(1)
        return f"{parent}/{code}" if parent else code
    if parent:
        slug = text[:48].strip()
        return f"{parent}/{slug}"
    return None
