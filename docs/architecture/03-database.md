# Архитектура: SQLite и модель категорий

## Назначение

Кэшировать списки категорий/фильтров с каждого сайта, чтобы **не парсить их при каждом запуске** приложения. Обновление — только по кнопке «Обновить категории».

---

## Схема таблицы `categories`

```sql
CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    site TEXT NOT NULL,
    category_code TEXT NOT NULL,
    category_name TEXT NOT NULL,
    last_updated TEXT NOT NULL,
    UNIQUE(site, category_code)
);

CREATE INDEX IF NOT EXISTS idx_categories_site ON categories(site);
```

| Поле | Тип | Описание |
|------|-----|----------|
| `id` | INTEGER PK | Surrogate key |
| `site` | TEXT | `checko` \| `kontur` |
| `category_code` | TEXT | Код или slug с сайта |
| `category_name` | TEXT | Отображаемое имя |
| `last_updated` | TEXT | ISO 8601 UTC |

---

## Таблица `regions` (Phase 1)

Кэш списка регионов для мультивыбора в GUI. Заполняется при «Обновить категории» вместе с категориями.

```sql
CREATE TABLE IF NOT EXISTS regions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    site TEXT NOT NULL,
    region_code TEXT NOT NULL,
    region_name TEXT NOT NULL,
    last_updated TEXT NOT NULL,
    UNIQUE(site, region_code)
);

CREATE INDEX IF NOT EXISTS idx_regions_site ON regions(site);
```

| Поле | Тип | Описание |
|------|-----|----------|
| `region_code` | TEXT | Значение для формы / internal id |
| `region_name` | TEXT | Отображаемое имя в GUI |

Методы `CategoryDB` (расширение):

- `load_regions_for_site(site: str) -> list[dict]`
- `save_regions_for_site(site: str, regions: list[dict]) -> None`

---

## API класса `CategoryDB`

```python
# db/category_db.py — контракт

class CategoryDB:
    def __init__(self, db_path: Path): ...

    def init_schema(self) -> None: ...

    def load_categories_for_site(self, site: str) -> list[dict]:
        """Returns [{"category_code", "category_name", "last_updated"}, ...] ordered by name."""

    def save_categories_for_site(self, site: str, categories: list[dict]) -> None:
        """Upsert batch; set last_updated=now for all touched rows."""
```

### save — upsert логика

1. `BEGIN TRANSACTION`
2. Для каждой категории: `INSERT ... ON CONFLICT(site, category_code) DO UPDATE SET category_name=..., last_updated=...`
3. Опционально: удалить категории site, которых нет в новом списке (full sync)
4. `COMMIT`

### load — пример SQL

```sql
SELECT category_code, category_name, last_updated
FROM categories
WHERE site = ?
ORDER BY category_name COLLATE NOCASE;
```

---

## Расширения Phase 3

### `task_presets`

```sql
CREATE TABLE task_presets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    site TEXT NOT NULL,
    name TEXT NOT NULL,
    params_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE(site, name)
);
```

### `task_runs`

```sql
CREATE TABLE task_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    site TEXT NOT NULL,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    status TEXT NOT NULL,
    params_json TEXT,
    output_path TEXT,
    companies_count INTEGER DEFAULT 0
);
```

---

## Расположение файла БД

| Режим | Путь |
|-------|------|
| Dev | `data/categories.db` (из `settings.DB_PATH`) |
| Installed app (Phase 4) | user data dir через `platformdirs` |

Создавать родительский каталог при `init_schema()`.

---

## Миграции

MVP: один файл `init_schema()` с CREATE IF NOT EXISTS.

При добавлении таблиц Phase 3 — простой `schema_version` в таблице `meta`:

```sql
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
-- key='schema_version', value='2'
```

---

## Тестирование (без Selenium)

```python
def test_save_and_load(tmp_path):
    db = CategoryDB(tmp_path / "test.db")
    db.init_schema()
    db.save_categories_for_site("checko", [
        {"category_code": "41", "category_name": "Строительство"},
    ])
    rows = db.load_categories_for_site("checko")
    assert len(rows) == 1
    assert rows[0]["category_code"] == "41"
```

---

## Связь с GUI

- `site` в БД совпадает с ключом вкладки / парсера
- ComboBox хранит `category_code` в `itemData`, показывает `category_name`
- `category` в JSON — текст **«Вид деятельности»** с карточки компании, не код из аккордеона
