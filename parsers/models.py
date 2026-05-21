"""Data transfer objects for parsers and tasks."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class TaskParams:
    site: str
    category_code: str | None
    regions: list[str]
    status: str
    okved_filter: str
    revenue_min_mln: float
    revenue_max_mln: float
    limit: int


@dataclass
class CompanyRecord:
    company_name: str
    okved: str
    category: str
    phones: list[str] = field(default_factory=list)
    leaders: list[str] = field(default_factory=list)
