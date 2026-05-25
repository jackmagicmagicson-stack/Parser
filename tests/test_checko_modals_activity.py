"""Unit tests for activity tree scrape helpers."""

from __future__ import annotations

import unittest

from parsers import checko_modals
from parsers.category_paths import build_child_path
from parsers.selectors import checko as sel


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

    def test_activity_path_from_label(self) -> None:
        self.assertEqual(
            checko_modals._activity_path_from_label("", "F Строительство"),
            "F",
        )
        self.assertEqual(
            checko_modals._activity_path_from_label("F", "41.20 Строительные работы"),
            "F/41.20",
        )
        self.assertEqual(
            build_child_path("F", "41 Обработка"),
            "F/41",
        )

    def test_dfs_state_limits(self) -> None:
        state = checko_modals._ActivityDfsState(
            progress=None,
            max_expand=2,
            max_nodes=3,
        )
        state.record_row("A", "A Сельское")
        state.record_row("B", "B Добыча")
        self.assertFalse(state.limit_reached())
        state.expand_clicks = 2
        self.assertTrue(state.limit_reached())
        state.expand_clicks = 0
        state.record_row("C", "C Производство")
        self.assertTrue(state.limit_reached())

    def test_activity_limits_constants(self) -> None:
        self.assertGreaterEqual(sel.MAX_ACTIVITY_EXPAND_CLICKS, 500)
        self.assertGreaterEqual(sel.MAX_ACTIVITY_NODES, 1000)

    def test_region_match_variants(self) -> None:
        variants = checko_modals._region_match_variants("77 Москва")
        self.assertIn("77 Москва", variants)
        self.assertIn("Москва", variants)
        self.assertIn("77", variants)

    def test_region_match_variants_name_only(self) -> None:
        variants = checko_modals._region_match_variants("Москва")
        self.assertEqual(variants, ["Москва"])

    def test_district_search_hint(self) -> None:
        hint = checko_modals._district_search_hint("Южный федеральный округ")
        self.assertEqual(hint, "южный")

    def test_region_storage_code(self) -> None:
        self.assertEqual(
            checko_modals._region_storage_code("77", "Москва"),
            "77",
        )
        self.assertEqual(
            checko_modals._region_storage_code("", "Волгоградская область"),
            "Волгоградская область",
        )

    def test_parse_region_scrape_rows(self) -> None:
        raw = [
            {"code": "77", "name": "Москва", "district": "Центральный федеральный округ"},
            {"code": "", "name": "Донецкая Народная Республика", "district": "Южный"},
        ]
        rows = checko_modals._parse_region_scrape_rows(raw)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1]["region_code"], "Донецкая Народная Республика")

    def test_revenue_mln_to_rubles(self) -> None:
        self.assertEqual(
            checko_modals._revenue_mln_to_rubles_str(1, 1_000_000),
            "1000000",
        )
        self.assertEqual(
            checko_modals._revenue_mln_to_rubles_str(10, 1_000_000),
            "10000000",
        )
        self.assertEqual(
            checko_modals._revenue_mln_to_rubles_str(100, 1_000_000),
            "100000000",
        )
        self.assertEqual(checko_modals._revenue_mln_to_rubles_str(0, 1_000_000), "")

    def test_region_search_queries(self) -> None:
        queries = checko_modals._region_search_queries(
            "34 Волгоградская область",
            spec={
                "region_code": "34",
                "region_name": "Волгоградская область",
                "district": "Южный федеральный округ",
            },
        )
        self.assertIn("Волгоградская область", queries)
        self.assertTrue(any("Волгоград" in q for q in queries))

    def test_region_match_with_spec(self) -> None:
        spec = {
            "region_code": "34",
            "region_name": "Волгоградская область",
            "district": "Южный федеральный округ",
        }
        variants = checko_modals._region_match_variants("34 Волгоградская область", spec=spec)
        self.assertIn("Волгоградская область", variants)


if __name__ == "__main__":
    unittest.main()
