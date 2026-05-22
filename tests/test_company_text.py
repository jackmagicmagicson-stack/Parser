"""Unit tests for shared company page text extraction."""

from __future__ import annotations

import unittest

from parsers.company_text import (
    extract_category,
    extract_leaders,
    extract_okved,
    normalize_phones,
)


class TestCompanyText(unittest.TestCase):
    def test_extract_okved_skips_postal_like_by_default(self) -> None:
        body = "ОКВЭД 77.11 и 41.20"
        self.assertEqual(extract_okved(body), "41.20")

    def test_extract_okved_without_postal_skip(self) -> None:
        body = "ОКВЭД 77.11"
        self.assertEqual(extract_okved(body, skip_postal_like=False), "77.11")

    def test_extract_leaders_strict_filters_noise(self) -> None:
        body = "Генеральный директор является Иванов Иван Иванович"
        self.assertEqual(extract_leaders(body, strict=True), [])

    def test_normalize_phones_from_string(self) -> None:
        self.assertEqual(
            normalize_phones("+7 1, +7 2"),
            ["+7 1", "+7 2"],
        )

    def test_extract_category_from_quoted_okved(self) -> None:
        body = 'ОКВЭД "Строительство зданий"'
        self.assertEqual(extract_category(body), "Строительство зданий")


if __name__ == "__main__":
    unittest.main()
