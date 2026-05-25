"""Unit tests for JSON export (four fields per spec)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from export.json_exporter import save_companies
from parsers.models import CompanyRecord, JSON_EXPORT_FIELDS


class TestJsonExporter(unittest.TestCase):
    def test_save_companies_writes_utf8_json(self) -> None:
        records = [
            CompanyRecord(
                company_name="ООО Тест",
                category="Строительство жилых зданий",
                phones=["+7 495 000-00-00"],
                leaders=["Иванов Иван Иванович"],
            ),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "out.json"
            save_companies(records, path)
            data = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(len(data), 1)
        self.assertEqual(set(data[0].keys()), set(JSON_EXPORT_FIELDS))
        self.assertEqual(data[0]["company_name"], "ООО Тест")
        self.assertNotIn("okved", data[0])

    def test_skips_empty_company_name(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "out.json"
            save_companies(
                [{"company_name": "", "category": "", "phones": [], "leaders": []}],
                path,
            )
            data = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(data, [])


if __name__ == "__main__":
    unittest.main()
