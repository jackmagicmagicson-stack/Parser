# Архитектура: стек и структура проекта

## Стек технологий

| Слой | Технология | Назначение |
|------|------------|------------|
| GUI | PySide6 (Qt6) | Кроссплатформенный desktop UI (Windows, macOS) |
| Автоматизация | Selenium 4.x + Chrome | Парсинг через браузерный интерфейс |
| Драйвер | Selenium Manager | Автовыбор chromedriver под ОС и версию Chrome |
| Хранение метаданных | SQLite3 (stdlib) | Кэш категорий по сайтам |
| Сериализация | json (stdlib) | Результаты задач |
| Конфиг | JSON + Python module | Пользовательские и дефолтные настройки |

### Почему не API (пока)

ТЗ явно указывает работу через веб-интерфейс без API-ключей. Архитектура допускает будущий `parsers/checko_api_client.py` без изменения GUI-контракта (`CompanyRecord`).

---

## Структура каталогов

```text
Parser/
├── main.py                      # Точка входа
├── requirements.txt
├── settings.json                # Пользовательский конфиг (gitignore optional)
├── settings.json.example
│
├── config/
│   └── settings.py              # Загрузка и валидация настроек
│
├── db/
│   └── category_db.py           # SQLite: categories, (presets, task_runs)
│
├── parsers/
│   ├── base_parser.py           # ABC, общие утilities
│   ├── models.py                # TaskParams, CompanyRecord
│   ├── webdriver_factory.py     # create_chrome_driver()
│   ├── checko_parser.py
│   └── selectors/
│       ├── checko.py              # CSS/XPath константы
│
├── export/
│   ├── json_exporter.py
│   ├── csv_exporter.py          # Bitrix24 CSV export
│   ├── bitrix_config.py
│   └── bitrix_validators.py
│
├── ui/
│   ├── main_window.py
│   ├── dialogs/
│   │   └── settings_dialog.py   # Параметры парсера (меню)
│   ├── components/
│   │   ├── revenue_field.py
│   │   └── stepper_spin_field.py  # Целочисленный spin с ▲▼
│   ├── widgets/
│   │   └── checko_tab.py
│   └── workers/
│       └── parse_worker.py
│
├── data/                        # SQLite (gitignore)
├── output/                      # JSON/CSV (gitignore)
└── logs/                        # app.log (gitignore)
```

---

## Модули и ответственность

### `main.py`

- Создание `QApplication`
- Инициализация `CategoryDB.init_schema()`
- Показ `MainWindow`

### `config/settings.py`

```python
from pathlib import Path
import json

def load_settings(path: Path = Path("settings.json")) -> dict:
    defaults = {...}
    if path.exists():
        with path.open(encoding="utf-8") as f:
            user = json.load(f)
        defaults.update(user)
    return defaults

SETTINGS = load_settings()
SITES = {"checko": "https://checko.ru/search/advanced"}
```

### `parsers/base_parser.py`

```python
from abc import ABC, abstractmethod

class BaseParser(ABC):
    site: str

    @abstractmethod
    def fetch_categories(self) -> list[dict]: ...

    @abstractmethod
    def run_task(self, params: TaskParams) -> list[CompanyRecord]: ...
```

### `parsers/models.py`

```python
@dataclass
class TaskParams:
    site: str
    activity_paths: list[str]  # виды деятельности из аккордеона
    regions: list[str]
    status: str
    okved_filter: str
    revenue_min_mln: float
    revenue_max_mln: float
    limit: int

@dataclass
class CompanyRecord:
    company_name: str
    category: str
    phones: list[str]
    leaders: list[str]
```

### `parsers/webdriver_factory.py`

```python
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

def create_chrome_driver(headless: bool = False) -> webdriver.Chrome:
    options = Options()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--disable-blink-features=AutomationControlled")
    return webdriver.Chrome(options=options)  # Selenium Manager подставит driver
```

---

## Поток данных (high-level)

```text
GUI (CheckoTab)
    │ click «Обновить категории»
    ▼
ParseWorker → CheckoParser.fetch_categories()
    │ Selenium → list[dict]
    ▼
CategoryDB.save_categories_for_site("checko", ...)
CategoryDB.save_regions_for_site("checko", ...)
    │ signal categories_updated
    ▼
GUI refresh QComboBox + QListWidget регионов

GUI click «Запустить задачу»
    ▼
ParseWorker → CheckoParser.run_task(TaskParams)
    │ list[CompanyRecord]
    ▼
json_exporter.save_companies → output/*.json
    │ signal finished
    ▼
GUI QMessageBox + progress 100%
```

---

## Кроссплатформенность

| Аспект | Подход |
|--------|--------|
| GUI | PySide6 — официальные wheels для win/mac |
| Paths | `pathlib.Path`, не hardcode `\` |
| Chrome | Selenium Manager |
| User data (Phase 4) | `platformdirs.user_data_dir("Parser", "MITA")` |

---

## Зависимости (requirements.txt)

```text
PySide6>=6.6.0
selenium>=4.15.0
```

Phase 2 optional: `keyring`  
Phase 3 optional: `openpyxl`  
Phase 4: `pyinstaller`

---

## Соглашения по коду

- Type hints для публичных методов
- Dataclasses для DTO (`TaskParams`, `CompanyRecord`)
- Селекторы только в `parsers/selectors/`
- Без business logic в UI — только сбор параметров и отображение

См. также: [02-gui-architecture.md](./02-gui-architecture.md), [03-database.md](./03-database.md)
