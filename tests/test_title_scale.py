"""Title scale derived from reference mockup."""

from __future__ import annotations

import unittest

from ui.theme.title_scale import REF_TITLE_PIXEL_SIZE, REF_VIEWPORT_WIDTH, title_pixel_size


class TitleScaleTests(unittest.TestCase):
    def test_reference_width(self) -> None:
        self.assertEqual(title_pixel_size(REF_VIEWPORT_WIDTH), REF_TITLE_PIXEL_SIZE)

    def test_app_default_width(self) -> None:
        self.assertEqual(title_pixel_size(1280), 108)

    def test_clamps_small(self) -> None:
        self.assertEqual(title_pixel_size(400), 64)


if __name__ == "__main__":
    unittest.main()
