"""OKVED path helpers (presentation only)."""

from __future__ import annotations


def leaf_paths(all_codes: list[str]) -> set[str]:
    """Paths that have no descendant in the same code list."""
    from parsers.category_paths import leaf_paths as _leaf_paths

    return _leaf_paths(all_codes)


def is_leaf_path(path: str, all_codes: list[str]) -> bool:
    return path in leaf_paths(all_codes)
