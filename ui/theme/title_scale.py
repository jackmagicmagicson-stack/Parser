"""Scale «Parser.» title from reference mockup proportions.

Reference artboard: 1024×675 px. Measured cap height of the wordmark ≈ 86 px
(≈ 8.4% of window width). At 1280 px that yields ~108 px pixel size.
"""

from __future__ import annotations

REF_VIEWPORT_WIDTH = 1024
REF_TITLE_PIXEL_SIZE = 86
TITLE_SIZE_MIN = 64
TITLE_SIZE_MAX = 112


def title_pixel_size(viewport_width: int) -> int:
    """Font pixel size for the Parser wordmark."""
    if viewport_width <= 0:
        viewport_width = REF_VIEWPORT_WIDTH
    scaled = round(REF_TITLE_PIXEL_SIZE * viewport_width / REF_VIEWPORT_WIDTH)
    return max(TITLE_SIZE_MIN, min(TITLE_SIZE_MAX, scaled))


def header_min_height(title_px: int) -> int:
    """Room for wordmark + tab underline + padding."""
    return title_px + 48


def line_art_height(title_px: int) -> int:
    """Decorative waves height — reference: ~title cap + lower band (~120px @ 108px title)."""
    return max(96, min(132, title_px + 18))


def line_art_min_width(title_px: int) -> int:
    """Minimum horizontal slot for art (aspect ~5.33:1 at viewBox 512×96)."""
    return max(300, min(460, round(title_px * 4.0)))
