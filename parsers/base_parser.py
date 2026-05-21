"""Abstract base class for site parsers."""

from __future__ import annotations

from abc import ABC, abstractmethod

from parsers.models import CompanyRecord, TaskParams


class BaseParser(ABC):
    site: str

    @abstractmethod
    def fetch_categories(self) -> list[dict]:
        """Fetch categories and regions from the site."""
        ...

    @abstractmethod
    def run_task(self, params: TaskParams) -> list[CompanyRecord]:
        """Run a parsing task with the given parameters."""
        ...
