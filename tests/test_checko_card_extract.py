"""Unit tests for checko company card text extraction."""

from __future__ import annotations

import unittest

from parsers.checko_card import (
    _fio_from_leader_line,
    _is_valid_person_name,
    parse_leaders_from_text,
)
from parsers.models import TaskParams, format_task_category


class TestCheckoCardExtract(unittest.TestCase):
    def test_format_task_category_from_labels(self) -> None:
        params = TaskParams(
            site="checko",
            activity_paths=["F/41.20"],
            activity_labels=["41.20 Строительство жилых и нежилых зданий"],
            regions=[],
            status="",
            okved_filter="",
            revenue_min_mln=0,
            revenue_max_mln=0,
            limit=10,
        )
        self.assertIn("41.20", format_task_category(params))

    def test_parse_leaders_director_and_founder_singular(self) -> None:
        body = """
        Директор Шептуховский Анатолий Васильевич ИНН 342001486503 с 17 января 2024 г.
        Учредитель Шептуховский Василий Анатольевич с 28 декабря 2002 г.
        """
        leaders = parse_leaders_from_text(body)
        self.assertIn("Шептуховский Анатолий Васильевич", leaders)
        self.assertIn("Шептуховский Василий Анатольевич", leaders)

    def test_parse_leaders_director_and_founders_plural(self) -> None:
        body = """
        Генеральный директор-председатель правления Белозёров Олег Валентинович ИНН 781306504007
        Учредители
        Дурасов Андрей Яковлевич с 23 апреля 2024 г.
        Хуммедов Сергей Валерьевич с 3 сентября 2024 г.
        """
        leaders = parse_leaders_from_text(body)
        self.assertIn("Белозёров Олег Валентинович", leaders)
        self.assertIn("Дурасов Андрей Яковлевич", leaders)
        self.assertIn("Хуммедов Сергей Валерьевич", leaders)

    def test_fio_from_leader_line(self) -> None:
        line = "Директор Шептуховский Анатолий Васильевич ИНН 342001486503"
        self.assertEqual(
            _fio_from_leader_line(line),
            "Шептуховский Анатолий Васильевич",
        )

    def test_is_valid_person_name_rejects_inn_line(self) -> None:
        self.assertFalse(_is_valid_person_name("является Иванов Иван"))


if __name__ == "__main__":
    unittest.main()
