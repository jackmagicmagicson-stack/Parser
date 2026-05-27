"""Unit tests for Bitrix24 CSV export."""

from __future__ import annotations

import csv
import tempfile
import unittest
from pathlib import Path

from export.bitrix_config import BITRIX_CSV_HEADERS, BITRIX_SERVICE_TYPE, BITRIX_SOURCE
from export.csv_exporter import (
    format_leaders_fields,
    parse_checko_address,
    record_to_bitrix_row,
    save_companies_csv,
    strip_okved_from_category,
)
from parsers.models import CompanyRecord


SAMPLE_RECORD = CompanyRecord(
    company_name='ООО "ВОЗРОЖДЕНИЕ"',
    category="01.10 Выращивание однолетних культур",
    phones=["78455121176", "78455121697"],
    leaders=["Ямщиков Михаил Витальевич"],
    address=(
        "412882, Саратовская область, м. р-н Лысогорский, "
        "с. п. Ширококарамышское, п. Барсучий, ул. Садовая, д. 43"
    ),
)


class TestStripOkvedFromCategory(unittest.TestCase):
    def test_removes_okved_prefix(self) -> None:
        self.assertEqual(
            strip_okved_from_category("01.10 Выращивание однолетних культур"),
            "Выращивание однолетних культур",
        )

    def test_removes_okved_from_multiple_categories(self) -> None:
        self.assertEqual(
            strip_okved_from_category("01.10 Foo; 02.20 Bar"),
            "Foo; Bar",
        )

    def test_empty_category(self) -> None:
        self.assertEqual(strip_okved_from_category(""), "")


class TestFormatLeadersFields(unittest.TestCase):
    def test_single_leader(self) -> None:
        name, comment = format_leaders_fields(["Ямщиков Михаил Витальевич"])
        self.assertEqual(name, "Ямщиков Михаил Витальевич")
        self.assertEqual(comment, "")

    def test_multiple_leaders(self) -> None:
        name, comment = format_leaders_fields(
            ["Ямщиков Михаил Витальевич", "Петров Пётр Петрович"]
        )
        self.assertEqual(name, "Ямщиков Михаил Витальевич")
        self.assertEqual(comment, "Петров Пётр Петрович")

    def test_empty_leaders(self) -> None:
        self.assertEqual(format_leaders_fields([]), ("", ""))


class TestParseCheckoAddress(unittest.TestCase):
    def test_parses_sample_address(self) -> None:
        addr = parse_checko_address(SAMPLE_RECORD.address)
        self.assertEqual(addr["postal_code"], "412882")
        self.assertIn("Саратовская область", addr["region"])
        self.assertIn("ул. Садовая", addr["street"])


class TestRecordToBitrixRow(unittest.TestCase):
    def test_maps_sample_record(self) -> None:
        row = record_to_bitrix_row(SAMPLE_RECORD, source_filename="test.json")
        self.assertEqual(len(row), len(BITRIX_CSV_HEADERS))

        idx = {h: i for i, h in enumerate(BITRIX_CSV_HEADERS)}
        self.assertEqual(
            row[idx["Название лида"]],
            'Выращивание однолетних культур - ООО "ВОЗРОЖДЕНИЕ"',
        )
        self.assertEqual(row[idx["Название компании"]], 'ООО "ВОЗРОЖДЕНИЕ"')
        self.assertEqual(row[idx["Мобильный телефон"]], "+78455121176")
        self.assertEqual(row[idx["Рабочий телефон"]], "+78455121697")
        self.assertEqual(row[idx["Имя"]], "Ямщиков Михаил Витальевич")
        self.assertEqual(row[idx["Фамилия"]], "")
        self.assertEqual(row[idx["Отчество"]], "")
        self.assertEqual(row[idx["Комментарий"]], "")
        self.assertEqual(row[idx["Источник"]], BITRIX_SOURCE)
        self.assertEqual(row[idx["Тип услуги"]], BITRIX_SERVICE_TYPE)
        self.assertEqual(row[idx["Источник телефона"]], "test.json")
        self.assertEqual(row[idx["Адрес"]], SAMPLE_RECORD.address)

    def test_extra_leaders_go_to_comment(self) -> None:
        record = CompanyRecord(
            company_name='ООО "Тест"',
            category="01.10 Выращивание однолетних культур",
            leaders=["Иванов Иван Иванович", "Петров Пётр Петрович"],
        )
        row = record_to_bitrix_row(record)
        idx = {h: i for i, h in enumerate(BITRIX_CSV_HEADERS)}
        self.assertEqual(row[idx["Имя"]], "Иванов Иван Иванович")
        self.assertEqual(row[idx["Комментарий"]], "Петров Пётр Петрович")


class TestSaveCompaniesCsv(unittest.TestCase):
    def test_writes_utf8_sig_csv_with_semicolon(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "out.csv"
            save_companies_csv([SAMPLE_RECORD], path, source_filename="leads.json")
            raw = path.read_bytes()
            self.assertTrue(raw.startswith(b"\xef\xbb\xbf"))
            text = raw.decode("utf-8-sig")
            rows = list(csv.reader(text.splitlines(), delimiter=";"))
        self.assertEqual(len(rows[0]), 64)
        self.assertEqual(rows[0], BITRIX_CSV_HEADERS)
        self.assertEqual(len(rows), 2)

    def test_deduplicates_by_lead_and_phones(self) -> None:
        duplicate = CompanyRecord(
            company_name='ООО "ВОЗРОЖДЕНИЕ"',
            category="01.10 Выращивание однолетних культур",
            phones=["78455121176", "78455121697"],
            leaders=["Ямщиков Михаил Витальевич"],
            address=SAMPLE_RECORD.address,
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "out.csv"
            save_companies_csv([SAMPLE_RECORD, duplicate], path)
            text = path.read_text(encoding="utf-8-sig")
            rows = list(csv.reader(text.splitlines(), delimiter=";"))
        self.assertEqual(len(rows), 2)


if __name__ == "__main__":
    unittest.main()
