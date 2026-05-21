"""SQLite storage for cached categories and regions."""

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
    last_updated TEXT NOT NULL,
    UNIQUE(site, region_code)
);

CREATE INDEX IF NOT EXISTS idx_regions_site ON regions(site);
"""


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
        """Load categories for a site. Phase 0: full implementation."""
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT category_code, category_name, last_updated
                FROM categories
                WHERE site = ?
                ORDER BY category_name COLLATE NOCASE
                """,
                (site,),
            ).fetchall()
        return [dict(row) for row in rows]

    def save_categories_for_site(self, site: str, categories: list[dict]) -> None:
        """Upsert categories for a site. Phase 0: full implementation."""
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            for cat in categories:
                conn.execute(
                    """
                    INSERT INTO categories (site, category_code, category_name, last_updated)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(site, category_code) DO UPDATE SET
                        category_name = excluded.category_name,
                        last_updated = excluded.last_updated
                    """,
                    (site, cat["category_code"], cat["category_name"], now),
                )
            codes = {c["category_code"] for c in categories}
            if codes:
                placeholders = ",".join("?" * len(codes))
                conn.execute(
                    f"""
                    DELETE FROM categories
                    WHERE site = ? AND category_code NOT IN ({placeholders})
                    """,
                    (site, *codes),
                )
            else:
                conn.execute("DELETE FROM categories WHERE site = ?", (site,))
            conn.commit()
        logger.info("Saved %d categories for site=%s", len(categories), site)

    def load_regions_for_site(self, site: str) -> list[dict]:
        """Load regions for a site."""
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT region_code, region_name, last_updated
                FROM regions
                WHERE site = ?
                ORDER BY region_name COLLATE NOCASE
                """,
                (site,),
            ).fetchall()
        return [dict(row) for row in rows]

    def save_regions_for_site(self, site: str, regions: list[dict]) -> None:
        """Upsert regions for a site."""
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            for reg in regions:
                conn.execute(
                    """
                    INSERT INTO regions (site, region_code, region_name, last_updated)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(site, region_code) DO UPDATE SET
                        region_name = excluded.region_name,
                        last_updated = excluded.last_updated
                    """,
                    (site, reg["region_code"], reg["region_name"], now),
                )
            codes = {r["region_code"] for r in regions}
            if codes:
                placeholders = ",".join("?" * len(codes))
                conn.execute(
                    f"""
                    DELETE FROM regions
                    WHERE site = ? AND region_code NOT IN ({placeholders})
                    """,
                    (site, *codes),
                )
            else:
                conn.execute("DELETE FROM regions WHERE site = ?", (site,))
            conn.commit()
        logger.info("Saved %d regions for site=%s", len(regions), site)
