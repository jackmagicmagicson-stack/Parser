"""Unit tests for CategoryDB (no Selenium)."""

from __future__ import annotations

import unittest

from db.category_db import CategoryDB


class TestCategoryDB(unittest.TestCase):
    def test_save_and_load_categories(self) -> None:
        db = CategoryDB(self.tmp / "test.db")
        db.init_schema()
        db.save_categories_for_site(
            "checko",
            [{"category_code": "F", "category_name": "F Строительство"}],
        )
        rows = db.load_categories_for_site("checko")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["category_code"], "F")

    def test_hierarchical_category_codes(self) -> None:
        db = CategoryDB(self.tmp / "hier.db")
        db.init_schema()
        db.save_categories_for_site(
            "checko",
            [
                {"category_code": "F", "category_name": "F Строительство"},
                {"category_code": "F/41.20", "category_name": "41.20 Здания"},
            ],
        )
        rows = db.load_categories_for_site("checko")
        codes = {r["category_code"] for r in rows}
        self.assertIn("F/41.20", codes)

    def test_count_cache_rows(self) -> None:
        db = CategoryDB(self.tmp / "count.db")
        db.init_schema()
        db.save_categories_for_site(
            "checko",
            [
                {"category_code": "A", "category_name": "A"},
                {"category_code": "B", "category_name": "B"},
            ],
        )
        db.save_regions_for_site(
            "checko",
            [{"region_code": "77", "region_name": "Москва"}],
        )
        self.assertEqual(db.count_cache_rows("checko"), 3)
        self.assertEqual(db.count_cache_rows("other"), 0)

    def test_save_and_load_regions(self) -> None:
        db = CategoryDB(self.tmp / "test2.db")
        db.init_schema()
        db.save_regions_for_site(
            "checko",
            [{"region_code": "77", "region_name": "Москва"}],
        )
        rows = db.load_regions_for_site("checko")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["region_name"], "Москва")

    def setUp(self) -> None:
        import tempfile
        from pathlib import Path

        self._tmp_ctx = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp_ctx.name)

    def tearDown(self) -> None:
        self._tmp_ctx.cleanup()


if __name__ == "__main__":
    unittest.main()
