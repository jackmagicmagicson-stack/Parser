"""Tests for search highlight HTML helper."""

from __future__ import annotations

import unittest

from ui.presentation.text_highlight import highlight_plain


class TextHighlightTests(unittest.TestCase):
    def test_highlight_wraps_match(self) -> None:
        html = highlight_plain("41.20 Строительство", "41.20")
        self.assertIn("41.20", html)
        self.assertIn("#A31621", html)

    def test_no_match_returns_escaped(self) -> None:
        self.assertEqual(highlight_plain("Алтай", "zzz"), "Алтай")


if __name__ == "__main__":
    unittest.main()
