"""JSON export for company records."""

from __future__ import annotations

import json
from pathlib import Path


def save_companies(records: list, path: Path | str) -> Path:
    """Save company records to a UTF-8 JSON file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = [r.to_dict() if hasattr(r, "to_dict") else r for r in records]
    payload = [r for r in payload if r.get("company_name")]
    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return path
