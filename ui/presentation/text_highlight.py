"""HTML helpers for search highlight in list labels."""

from __future__ import annotations

import html

from ui.theme.tokens import ACCENT


def highlight_plain(text: str, needle: str) -> str:
    """Return HTML with matched substring wrapped in accent span."""
    if not needle:
        return html.escape(text)
    low_text = text.lower()
    low_needle = needle.lower()
    idx = low_text.find(low_needle)
    if idx < 0:
        return html.escape(text)
    start, end = idx, idx + len(needle)
    return (
        f'{html.escape(text[:start])}'
        f'<span style="color: {ACCENT}; font-weight: 600;">'
        f"{html.escape(text[start:end])}"
        f"</span>"
        f"{html.escape(text[end:])}"
    )


def leaf_label_html(name: str, code: str, *, checked: bool, needle: str = "") -> str:
    """Leaf row: optional accent on OKVED code when checked."""
    code_part = code.split("/")[-1] if code else ""
    if checked and code_part and code_part in name:
        pos = name.find(code_part)
        if pos >= 0:
            before = html.escape(name[:pos])
            mid = (
                f'<span style="color: {ACCENT}; font-weight: 600;">'
                f"{html.escape(name[pos : pos + len(code_part)])}"
                f"</span>"
            )
            after = html.escape(name[pos + len(code_part) :])
            body = before + mid + after
            return highlight_needle_in_html(body, needle) if needle else body
    plain = html.escape(name)
    if not needle:
        return plain
    return highlight_plain(name, needle)


def highlight_needle_in_html(body: str, needle: str) -> str:
    """Highlight needle in already-escaped/html-mixed body (plain segments only)."""
    if not needle:
        return body
    # Only safe when body has no tags; fallback to plain highlight on strip
    if "<" in body:
        return body
    return highlight_plain(body, needle)
