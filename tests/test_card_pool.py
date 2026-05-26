"""Unit tests for parallel company card pool."""

from __future__ import annotations

import unittest
from unittest.mock import MagicMock

from parsers.card_pool import CardPoolStats, collect_company_cards, resolve_worker_count
from parsers.models import CompanyRecord, TaskParams


def _task_params() -> TaskParams:
    return TaskParams(
        site="checko",
        activity_paths=["F/41.20"],
        activity_labels=["41.20 Test"],
        regions=[],
        status="",
        okved_filter="",
        revenue_min_mln=0,
        revenue_max_mln=0,
        limit=10,
    )


class TestResolveWorkerCount(unittest.TestCase):
    def test_caps_by_max_and_path_count(self) -> None:
        settings = {"CARD_PARSER_WORKERS": 8, "CARD_PARSER_WORKERS_MAX": 4}
        self.assertEqual(resolve_worker_count(settings, 2), 2)
        self.assertEqual(resolve_worker_count(settings, 10), 4)

    def test_minimum_one(self) -> None:
        self.assertEqual(resolve_worker_count({}, 0), 1)


class TestCollectCompanyCards(unittest.TestCase):
    def test_dedupes_and_respects_limit(self) -> None:
        parser = MagicMock()
        parser._settings = {
            "CARD_PARSER_WORKERS": 2,
            "CARD_PARSER_WORKERS_MAX": 4,
            "SLEEP_BETWEEN_REQUESTS": 0,
        }
        parser._emit = MagicMock()
        parser._sleep = MagicMock()
        parser._driver_factory = MagicMock(return_value=MagicMock())

        calls: list[str] = []

        def parse_page(_driver, href: str, _params: TaskParams) -> CompanyRecord:
            calls.append(href)
            if href.endswith("/1"):
                return CompanyRecord(company_name="Same Co", category="cat")
            return CompanyRecord(company_name=f"Co {href[-1]}", category="cat")

        parser._parse_company_page.side_effect = parse_page

        paths = ["/company/1", "/company/2", "/company/3"]
        records, stats = collect_company_cards(
            parser,
            paths,
            _task_params(),
            limit=2,
            settings=parser._settings,
        )
        self.assertEqual(len(records), 2)
        self.assertEqual(len({r.company_name.lower() for r in records}), 2)
        self.assertEqual(stats.skipped, 0)
        self.assertGreaterEqual(parser._driver_factory.call_count, 1)

    def test_captcha_recorded_not_fatal(self) -> None:
        from selenium.common.exceptions import WebDriverException

        parser = MagicMock()
        parser._settings = {
            "CARD_PARSER_WORKERS": 1,
            "CARD_PARSER_WORKERS_MAX": 4,
            "SLEEP_BETWEEN_REQUESTS": 0,
        }
        parser._emit = MagicMock()
        parser._sleep = MagicMock()
        parser._driver_factory = MagicMock(return_value=MagicMock())

        def parse_page(_driver, href: str, _params: TaskParams) -> CompanyRecord:
            if href.endswith("/bad"):
                raise WebDriverException("CAPTCHA: test")
            return CompanyRecord(company_name="OK", category="c")

        parser._parse_company_page.side_effect = parse_page

        records, stats = collect_company_cards(
            parser,
            ["/company/ok", "/company/bad"],
            _task_params(),
            limit=5,
            settings={"CARD_PARSER_WORKERS": 2, "CARD_PARSER_WORKERS_MAX": 4, "SLEEP_BETWEEN_REQUESTS": 0},
        )
        self.assertEqual(len(records), 1)
        self.assertEqual(stats.captcha_hits, ["/company/bad"])


if __name__ == "__main__":
    unittest.main()
