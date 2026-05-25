"""Chrome WebDriver factory using Selenium Manager."""

from __future__ import annotations

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.remote.webdriver import WebDriver

from config.settings import SETTINGS


def create_chrome_driver(
    headless: bool | None = None,
    options: Options | None = None,
) -> WebDriver:
    """Create a Chrome WebDriver instance with sensible defaults."""
    if options is None:
        options = Options()
    if headless is None:
        headless = bool(SETTINGS.get("CHROME_HEADLESS", False))
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--window-size=1280,900")
    return webdriver.Chrome(options=options)
