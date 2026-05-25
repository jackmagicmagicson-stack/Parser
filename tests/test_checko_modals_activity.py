"""Unit tests for activity tree scrape helpers."""

from __future__ import annotations

import unittest

from parsers import checko_modals


class TestCheckoModalsActivity(unittest.TestCase):
    def test_shallow_cache_detection(self) -> None:
        shallow = [
            {"category_code": "F", "category_name": "F Строительство"},
            {"category_code": "G", "category_name": "G Торговля"},
        ]
        deep = shallow + [
            {"category_code": "F/41.20", "category_name": "41.20 Здания"},
        ]
        self.assertTrue(checko_modals._is_shallow_activity_cache(shallow))
        self.assertFalse(checko_modals._is_shallow_activity_cache(deep))
        self.assertTrue(checko_modals._is_shallow_activity_cache([]))


if __name__ == "__main__":
    unittest.main()
