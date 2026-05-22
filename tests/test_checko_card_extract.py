"""Unit tests for checko company card text extraction."""

from __future__ import annotations

import unittest

from parsers.checko_card import (
    parse_activities,
    parse_leaders,
    _is_valid_person_name,
)


class TestCheckoCardExtract(unittest.TestCase):
    def test_parse_activities_filters_by_selection(self) -> None:
        body = """
        Вид деятельности
        41.20 Строительство зданий
        62.01 Разработка ПО
        Руководство
        """
        result = parse_activities(body, ["F/41.20"])
        self.assertIn("41.20", result)
        self.assertNotIn("62.01", result)

    def test_parse_leaders_director_and_founders(self) -> None:
        body = """
        Генеральный директор-председатель правления Белозёров Олег Валентинович ИНН 781306504007
        Учредители
        Дурасов Андрей Яковлевич с 23 апреля 2024 г.
        Хуммедов Сергей Валерьевич с 3 сентября 2024 г.
        """
        leaders = parse_leaders(body)
        self.assertIn("Белозёров Олег Валентинович", leaders)
        self.assertIn("Дурасов Андрей Яковлевич", leaders)
        self.assertIn("Хуммедов Сергей Валерьевич", leaders)

    def test_is_valid_person_name_rejects_inn_line(self) -> None:
        self.assertFalse(_is_valid_person_name("является Иванов Иван"))


if __name__ == "__main__":
    unittest.main()
