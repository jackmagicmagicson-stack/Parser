"""Unit tests for checko search results pagination helpers."""

from __future__ import annotations

import unittest

from parsers import checko_results


class TestCheckoResults(unittest.TestCase):
    def test_parse_results_range(self) -> None:
        info = checko_results.parse_results_range_text("Компании с 1 по 25 из 51")
        self.assertIsNotNone(info)
        assert info is not None
        self.assertEqual(info["start"], 1)
        self.assertEqual(info["end"], 25)
        self.assertEqual(info["total"], 51)

    def test_parse_results_range_last_page(self) -> None:
        info = checko_results.parse_results_range_text("Компании с 51 по 51 из 51")
        assert info is not None
        self.assertEqual(info["end"], 51)
        self.assertEqual(info["total"], 51)

    def test_needs_another_page(self) -> None:
        info = {"start": 1, "end": 25, "total": 51}
        self.assertTrue(checko_results.needs_another_page(info, 10, 50))
        self.assertFalse(checko_results.needs_another_page(info, 50, 50))
        self.assertFalse(
            checko_results.needs_another_page(
                {"start": 51, "end": 51, "total": 51}, 1, 50
            )
        )

    def test_needs_another_page_large_total(self) -> None:
        info = {"start": 1, "end": 25, "total": 852}
        self.assertTrue(checko_results.needs_another_page(info, 25, 51))
        self.assertFalse(checko_results.needs_another_page(info, 51, 51))


if __name__ == "__main__":
    unittest.main()
