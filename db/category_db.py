"""SQLite storage for cached activity types (categories) and regions."""

from __future__ import annotations

import logging
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger(__name__)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    site TEXT NOT NULL,
    category_code TEXT NOT NULL,
    category_name TEXT NOT NULL,
    last_updated TEXT NOT NULL,
    UNIQUE(site, category_code)
);

CREATE INDEX IF NOT EXISTS idx_categories_site ON categories(site);

CREATE TABLE IF NOT EXISTS regions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    site TEXT NOT NULL,
    region_code TEXT NOT NULL,
    region_name TEXT NOT NULL,
    district TEXT,
    last_updated TEXT NOT NULL,
    UNIQUE(site, region_code)
);

CREATE INDEX IF NOT EXISTS idx_regions_site ON regions(site);
"""

_CACHE_TABLES: dict[str, dict[str, str]] = {
    "categories": {
        "table": "categories",
        "code_col": "category_code",
        "name_col": "category_name",
        "order_col": "category_name",
    },
    "regions": {
        "table": "regions",
        "code_col": "region_code",
        "name_col": "region_name",
        "order_col": "region_name",
    },
}


class CategoryDB:
    def __init__(self, db_path: Path | str) -> None:
        self.db_path = Path(db_path)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_schema(self) -> None:
        """Create database file and tables if they do not exist."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.executescript(_SCHEMA)
            conn.commit()

    def load_categories_for_site(self, site: str) -> list[dict]:
        """Load activity types (вид деятельности) for a site."""
        return self._load_for_site("categories", site)

    def save_categories_for_site(self, site: str, categories: list[dict]) -> None:
        """Upsert activity types for a site."""
        self._save_for_site("categories", site, categories)

    def load_regions_for_site(self, site: str) -> list[dict]:
        """Load regions for a site."""
        return self._load_for_site("regions", site)

    def save_regions_for_site(self, site: str, regions: list[dict]) -> None:
        """Upsert regions for a site."""
        self._save_for_site("regions", site, regions)

    def _load_for_site(self, kind: str, site: str) -> list[dict]:
        meta = _CACHE_TABLES[kind]
        with self._connect() as conn:
            rows = conn.execute(
                f"""
                SELECT {meta["code_col"]}, {meta["name_col"]}, last_updated
                FROM {meta["table"]}
                WHERE site = ?
                ORDER BY {meta["order_col"]} COLLATE NOCASE
                """,
                (site,),
            ).fetchall()
        return [dict(row) for row in rows]

    def _save_for_site(self, kind: str, site: str, items: list[dict]) -> None:
        meta = _CACHE_TABLES[kind]
        code_key = meta["code_col"]
        name_key = meta["name_col"]
        table = meta["table"]
        now = datetime.now(timezone.utc).isoformat()

        with self._connect() as conn:
            for item in items:
                if kind == "regions":
                    conn.execute(
                        f"""
                        INSERT INTO {table}
                            (site, {code_key}, {name_key}, district, last_updated)
                        VALUES (?, ?, ?, ?, ?)
                        ON CONFLICT(site, {code_key}) DO UPDATE SET
                            {name_key} = excluded.{name_key},
                            district = excluded.district,
                            last_updated = excluded.last_updated
                        """,
                        (
                            site,
                            item[code_key],
                            item[name_key],
                            item.get("district", ""),
                            now,
                        ),
                    )
                else:
                    conn.execute(
                        f"""
                        INSERT INTO {table} (site, {code_key}, {name_key}, last_updated)
                        VALUES (?, ?, ?, ?)
                        ON CONFLICT(site, {code_key}) DO UPDATE SET
                            {name_key} = excluded.{name_key},
                            last_updated = excluded.last_updated
                        """,
                        (site, item[code_key], item[name_key], now),
                    )
            codes = {item[code_key] for item in items}
            if codes:
                placeholders = ",".join("?" * len(codes))
                conn.execute(
                    f"""
                    DELETE FROM {table}
                    WHERE site = ? AND {code_key} NOT IN ({placeholders})
                    """,
                    (site, *codes),
                )
            else:
                conn.execute(f"DELETE FROM {table} WHERE site = ?", (site,))
            conn.commit()

        logger.info("Saved %d %s for site=%s", len(items), kind, site)

    def count_cache_rows(self, site: str) -> int:
        """Total cached categories + regions rows."""
        with self._connect() as conn:
            total = 0
            for meta in _CACHE_TABLES.values():
                row = conn.execute(
                    f"SELECT COUNT(*) AS n FROM {meta['table']} WHERE site = ?",
                    (site,),
                ).fetchone()
                total += int(row["n"])
        return total
