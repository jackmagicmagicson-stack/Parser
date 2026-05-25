"""Unit tests for shared company page text extraction."""

from __future__ import annotations

import unittest

from parsers.company_text import (
    extract_category,
    extract_leaders,
    extract_okved,
    format_phone_ru,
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

    def test_format_phone_ru_from_plus7(self) -> None:
        self.assertEqual(format_phone_ru("+7 844 446-34-22"), "78444463422")
        self.assertEqual(format_phone_ru("79998887777"), "79998887777")

    def test_format_phone_ru_from_eight(self) -> None:
        self.assertEqual(format_phone_ru("8 (999) 888-77-77"), "79998887777")

    def test_format_phone_ru_ten_digits(self) -> None:
        self.assertEqual(format_phone_ru("9998887777"), "79998887777")

    def test_normalize_phones_dedupes_and_formats(self) -> None:
        self.assertEqual(
            normalize_phones(["+7 (495) 123-45-67", "84951234567"]),
            ["74951234567"],
        )

    def test_extract_category_from_quoted_okved(self) -> None:
        body = 'ОКВЭД "Строительство зданий"'
        self.assertEqual(extract_category(body), "Строительство зданий")


if __name__ == "__main__":
    unittest.main()
