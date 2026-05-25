"""Data transfer objects for parsers and tasks."""

from __future__ import annotations

from dataclasses import dataclass, field

JSON_EXPORT_FIELDS = ("company_name", "category", "phones", "leaders")


@dataclass
class TaskParams:
    site: str
    activity_paths: list[str]
    regions: list[str]
    status: str
    okved_filter: str
    revenue_min_mln: float
    revenue_max_mln: float
    limit: int
    region_specs: list[dict] = field(default_factory=list)


@dataclass
class CompanyRecord:
    company_name: str
    category: str
    phones: list[str] = field(default_factory=list)
    leaders: list[str] = field(default_factory=list)
    activity_path: str = ""

    def to_export_dict(self) -> dict:
        """Serialize only the four fields required by the spec."""
        return {
            "company_name": self.company_name,
            "category": self.category,
            "phones": self.phones,
            "leaders": self.leaders,
        }
