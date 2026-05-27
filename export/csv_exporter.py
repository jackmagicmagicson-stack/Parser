"""Bitrix24 CSV export for company records (64-column import template)."""

from __future__ import annotations

import csv
import re
from pathlib import Path

from export.bitrix_config import (
    BITRIX_CSV_HEADERS,
    BITRIX_SERVICE_TYPE,
    BITRIX_SOURCE,
    CSV_OUTPUT_DELIMITER,
    DEDUP_LEAD_NAME_IDX,
    DEDUP_MOBILE_PHONE_IDX,
    DEDUP_WORK_PHONE_IDX,
)
from export.bitrix_validators import clean_phone, is_valid_phone
from export.json_exporter import record_to_dict

_POSTAL_CODE_RE = re.compile(r"\b(\d{6})\b")
_REGION_RE = re.compile(
    r"([^,]+?(?:область|край|республика|АО|округ))",
    re.IGNORECASE,
)
_SETTLEMENT_RE = re.compile(
    r"(?:г\.|п\.|с\.|пос\.|ст\.|д\.)\s*([^,]+)",
    re.IGNORECASE,
)
_STREET_RE = re.compile(
    r"((?:ул\.|пр\.|пер\.|ш\.|наб\.|б-р\.|пр-т\.|просп\.|пл\.).+)$",
    re.IGNORECASE,
)
_OKVED_PREFIX_RE = re.compile(r"^\s*\d{2}\.\d{1,2}(?:\.\d{1,2})?\s+")


def strip_okved_from_category(category: str) -> str:
    """Remove leading OKVED code from category label(s), e.g. '01.10 Foo' -> 'Foo'."""
    raw = (category or "").strip()
    if not raw:
        return ""
    parts = [p.strip() for p in raw.split(";") if p.strip()]
    cleaned = [_OKVED_PREFIX_RE.sub("", part).strip() for part in parts]
    return "; ".join(p for p in cleaned if p)


def format_leaders_fields(leaders: list[str]) -> tuple[str, str]:
    """First leader -> Имя; remaining leaders -> Комментарий."""
    names = [str(name).strip() for name in leaders if str(name).strip()]
    if not names:
        return "", ""
    primary = names[0]
    comment = "; ".join(names[1:]) if len(names) > 1 else ""
    return primary, comment

def parse_checko_address(address: str) -> dict[str, str]:
    """Best-effort parse of Checko-style Russian addresses."""
    raw = (address or "").strip()
    if not raw:
        return {
            "postal_code": "",
            "region": "",
            "city": "",
            "street": "",
        }

    postal_code = ""
    m = _POSTAL_CODE_RE.search(raw)
    if m:
        postal_code = m.group(1)

    region = ""
    m = _REGION_RE.search(raw)
    if m:
        region = m.group(1).strip()

    city = ""
    m = _SETTLEMENT_RE.search(raw)
    if m:
        prefix = m.group(0).split()[0]
        city = f"{prefix} {m.group(1).strip()}".strip()

    street = ""
    m = _STREET_RE.search(raw)
    if m:
        street = m.group(1).strip()

    return {
        "postal_code": postal_code,
        "region": region,
        "city": city,
        "street": street,
    }


def _phone_for_csv(raw: str) -> str:
    phone = clean_phone(raw)
    if not is_valid_phone(phone):
        return ""
    return phone


def record_to_bitrix_row(record, *, source_filename: str = "") -> list[str]:
    """Map a CompanyRecord or dict to a 64-column Bitrix CSV row."""
    data = record_to_dict(record)
    company_name = (data.get("company_name") or "").strip()
    category = (data.get("category") or "").strip()
    address_raw = (data.get("address") or "").strip()
    addr = parse_checko_address(address_raw)

    category_label = strip_okved_from_category(category)
    lead_name = (
        f"{category_label} - {company_name}" if category_label else company_name
    )

    phones = data.get("phones") or []
    mobile = _phone_for_csv(phones[0]) if len(phones) > 0 else ""
    work = _phone_for_csv(phones[1]) if len(phones) > 1 else ""

    leaders = data.get("leaders") or []
    leader_name, leaders_comment = format_leaders_fields(leaders)

    row: list[str] = []
    for header in BITRIX_CSV_HEADERS:
        if header == "ID":
            row.append("")
        elif header == "Название лида":
            row.append(lead_name)
        elif header == "Имя":
            row.append(leader_name)
        elif header == "Комментарий":
            row.append(leaders_comment)
        elif header == "Адрес":
            row.append(address_raw)
        elif header == "Улица, номер дома":
            row.append(addr["street"])
        elif header == "Населенный пункт":
            row.append(addr["city"])
        elif header == "Регион":
            row.append(addr["region"])
        elif header == "Почтовый индекс":
            row.append(addr["postal_code"])
        elif header == "Рабочий телефон":
            row.append(work)
        elif header == "Мобильный телефон":
            row.append(mobile)
        elif header == "Название компании":
            row.append(company_name)
        elif header == "Источник":
            row.append(BITRIX_SOURCE)
        elif header == "Тип услуги":
            row.append(BITRIX_SERVICE_TYPE)
        elif header == "Источник телефона":
            row.append(source_filename)
        else:
            row.append("")
    return row


def _dedup_key(row: list[str]) -> tuple[str, str, str]:
    return (
        row[DEDUP_LEAD_NAME_IDX],
        row[DEDUP_WORK_PHONE_IDX],
        row[DEDUP_MOBILE_PHONE_IDX],
    )


def _error_row_values(raw: dict) -> list[str]:
    return record_to_bitrix_row(raw)


def write_csv(
    rows: list[list[str]],
    errors: list[dict],
    output_path: Path | str,
) -> None:
    """Write Bitrix CSV with optional error section."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    ncol = len(BITRIX_CSV_HEADERS)
    marker_pad = [""] * (ncol - 1) if ncol > 1 else []

    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(
            f,
            delimiter=CSV_OUTPUT_DELIMITER,
            quoting=csv.QUOTE_MINIMAL,
        )
        writer.writerow(BITRIX_CSV_HEADERS)
        for row in rows:
            writer.writerow(row)

        if errors:
            writer.writerow(["=== ОШИБКИ ==="] + marker_pad)
            err_headers = list(BITRIX_CSV_HEADERS) + ["Ошибка"]
            writer.writerow(err_headers)
            for err in errors:
                raw = err.get("data") or {}
                line = _error_row_values(raw)
                line.append(str(err.get("error", "")))
                writer.writerow(line)


def save_companies_csv(
    records: list,
    path: Path | str,
    *,
    source_filename: str = "",
) -> Path:
    """Convert company records to Bitrix24 CSV and save to disk."""
    path = Path(path)
    source = source_filename or path.name

    rows: list[list[str]] = []
    seen: set[tuple[str, str, str]] = set()
    errors: list[dict] = []

    for i, record in enumerate(records, start=1):
        try:
            data = record_to_dict(record)
            if not (data.get("company_name") or "").strip():
                continue
            row = record_to_bitrix_row(data, source_filename=source)
            key = _dedup_key(row)
            if key in seen:
                continue
            seen.add(key)
            rows.append(row)
        except Exception as exc:
            raw = record_to_dict(record) if hasattr(record, "to_export_dict") or isinstance(record, dict) else {}
            errors.append({"row": i, "error": str(exc), "data": raw})

    write_csv(rows, errors, path)
    return path
