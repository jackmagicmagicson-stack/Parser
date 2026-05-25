"""Data transfer objects for parsers and tasks."""

from __future__ import annotations

from dataclasses import dataclass, field

from parsers.company_text import normalize_phones

JSON_EXPORT_FIELDS = (
    "company_name",
    "category",
    "leaders",
    "phones",
    "address",
)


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
    activity_labels: list[str] = field(default_factory=list)


def format_task_category(params: TaskParams) -> str:
    """Вид деятельности из фильтра задачи (не с карточки компании)."""
    labels = [lb.strip() for lb in params.activity_labels if lb and str(lb).strip()]
    if labels:
        seen: set[str] = set()
        unique: list[str] = []
        for lb in labels:
            key = lb.lower()
            if key in seen:
                continue
            seen.add(key)
            unique.append(lb)
        return "; ".join(unique)
    paths = [p.strip() for p in params.activity_paths if p and str(p).strip()]
    return "; ".join(paths)


@dataclass
class CompanyRecord:
    company_name: str
    category: str
    phones: list[str] = field(default_factory=list)
    leaders: list[str] = field(default_factory=list)
    address: str = ""
    activity_path: str = ""

    def to_export_dict(self) -> dict:
        """Serialize export fields for JSON report."""
        return {
            "company_name": self.company_name,
            "category": self.category,
            "leaders": self.leaders,
            "phones": normalize_phones(self.phones),
            "address": self.address,
        }
