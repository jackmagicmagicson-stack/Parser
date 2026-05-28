"""Unit tests for settings load/save and runtime patch."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from config.settings import (
    DEFAULTS,
    apply_settings_patch,
    load_settings,
    save_settings,
)
from parsers.card_pool import resolve_worker_count
from parsers.webdriver_factory import driver_factory_for_settings


class TestSettingsPersistence(unittest.TestCase):
    def test_save_and_load_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "settings.json"
            data = load_settings(path)
            data["CARD_PARSER_WORKERS"] = 7
            data["CARD_PARSER_WORKERS_MAX"] = 7
            data["CHROME_HEADLESS"] = True
            save_settings(data, path)

            loaded = load_settings(path)
            self.assertEqual(loaded["CARD_PARSER_WORKERS"], 7)
            self.assertEqual(loaded["CARD_PARSER_WORKERS_MAX"], 7)
            self.assertTrue(loaded["CHROME_HEADLESS"])

    def test_save_preserves_unknown_keys(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "settings.json"
            path.write_text(
                json.dumps({"CUSTOM_KEY": "keep", "CARD_PARSER_WORKERS": 3}),
                encoding="utf-8",
            )
            data = load_settings(path)
            data["CHROME_HEADLESS"] = False
            save_settings(data, path)

            raw = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(raw["CUSTOM_KEY"], "keep")
            self.assertFalse(raw["CHROME_HEADLESS"])
            for key in DEFAULTS:
                self.assertIn(key, raw)

    def test_apply_settings_patch_updates_global(self) -> None:
        from config import settings as settings_module

        original_workers = settings_module.SETTINGS["CARD_PARSER_WORKERS"]
        try:
            apply_settings_patch({"CARD_PARSER_WORKERS": 5, "CARD_PARSER_WORKERS_MAX": 5})
            self.assertEqual(settings_module.SETTINGS["CARD_PARSER_WORKERS"], 5)
            self.assertEqual(resolve_worker_count(settings_module.SETTINGS, 50), 5)
        finally:
            apply_settings_patch(
                {
                    "CARD_PARSER_WORKERS": original_workers,
                    "CARD_PARSER_WORKERS_MAX": settings_module.DEFAULTS[
                        "CARD_PARSER_WORKERS_MAX"
                    ],
                }
            )


class TestDriverFactoryForSettings(unittest.TestCase):
    @patch("parsers.webdriver_factory.create_chrome_driver")
    def test_headless_from_settings(self, mock_create: MagicMock) -> None:
        factory = driver_factory_for_settings({"CHROME_HEADLESS": True})
        factory()
        mock_create.assert_called_once_with(headless=True)


if __name__ == "__main__":
    unittest.main()
