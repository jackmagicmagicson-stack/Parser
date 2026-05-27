"""Unit tests for Bitrix24 CSV export."""

from __future__ import annotations

import csv
import tempfile
import unittest
from pathlib import Path

from export.bitrix_config import BITRIX_CSV_HEADERS, BITRIX_SERVICE_TYPE, BITRIX_SOURCE
from export.csv_exporter import (
    parse_checko_address,
    record_to_bitrix_row,
    save_companies_csv,
    split_fio,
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


class TestSplitFio(unittest.TestCase):
    def test_three_part_fio(self) -> None:
        last, first, middle, full = split_fio("Ямщиков Михаил Витальевич")
        self.assertEqual(last, "Ямщиков")
        self.assertEqual(first, "Михаил")
        self.assertEqual(middle, "Витальевич")
        self.assertEqual(full, "Михаил Ямщиков")

    def test_two_part_fio(self) -> None:
        last, first, middle, full = split_fio("Иванов Иван")
        self.assertEqual(last, "Иванов")
        self.assertEqual(first, "Иван")
        self.assertEqual(middle, "")
        self.assertEqual(full, "Иван Иванов")

    def test_empty_fio(self) -> None:
        self.assertEqual(split_fio(""), ("", "", "", ""))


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
            '01.10 Выращивание однолетних культур - ООО "ВОЗРОЖДЕНИЕ"',
        )
        self.assertEqual(row[idx["Название компании"]], 'ООО "ВОЗРОЖДЕНИЕ"')
        self.assertEqual(row[idx["Мобильный телефон"]], "+78455121176")
        self.assertEqual(row[idx["Рабочий телефон"]], "+78455121697")
        self.assertEqual(row[idx["Фамилия"]], "Ямщиков")
        self.assertEqual(row[idx["Имя"]], "Михаил")
        self.assertEqual(row[idx["Отчество"]], "Витальевич")
        self.assertEqual(row[idx["Источник"]], BITRIX_SOURCE)
        self.assertEqual(row[idx["Тип услуги"]], BITRIX_SERVICE_TYPE)
        self.assertEqual(row[idx["Источник телефона"]], "test.json")
        self.assertEqual(row[idx["Адрес"]], SAMPLE_RECORD.address)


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
