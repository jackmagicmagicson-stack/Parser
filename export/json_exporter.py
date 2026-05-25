"""JSON export for company records (four fields per spec)."""

from __future__ import annotations

import json
from pathlib import Path

from parsers.models import JSON_EXPORT_FIELDS


def record_to_dict(record) -> dict:
    """Convert a CompanyRecord or dict to export payload."""
    if hasattr(record, "to_export_dict"):
        data = record.to_export_dict()
    elif isinstance(record, dict):
        data = {k: record.get(k, "" if k != "phones" and k != "leaders" else []) for k in JSON_EXPORT_FIELDS}
    else:
        raise TypeError(f"Unsupported record type: {type(record)!r}")
    return {k: data.get(k, [] if k in ("phones", "leaders") else "") for k in JSON_EXPORT_FIELDS}


def save_companies(records: list, path: Path | str) -> Path:
    """Save company records to a UTF-8 JSON file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = [record_to_dict(r) for r in records]
    payload = [r for r in payload if r.get("company_name")]
    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return path
