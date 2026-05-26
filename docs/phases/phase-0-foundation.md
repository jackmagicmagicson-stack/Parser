# Phase 0 — Foundation (каркас проекта)

**Цель:** подготовить репозиторий и минимальный runnable shell без бизнес-логики парсинга.

**Длительность (оценка):** 2–3 дня  
**Предшествует:** [Phase 1](./phase-1-mvp-checko.md)

---

## Задачи

### 0.1 Инициализация репозитория

- [ ] Создать структуру каталогов (см. [architecture/01-stack-and-structure.md](../architecture/01-stack-and-structure.md))
- [ ] `requirements.txt`: PySide6, selenium
- [x] `.gitignore`: `data/`, `output/`, `logs/`, `__pycache__/`, `.env`, `*.db`, `.venv/`, IDE, Selenium-артефакты
- [ ] `README.md` в корне — как запустить (кратко, ссылка на `docs/`)

### 0.2 Конфигурация

- [ ] `config/settings.py` — загрузка JSON, dataclass или dict с дефолтами
- [ ] `settings.json.example` — шаблон без секретов
- [ ] Параметры: `SLEEP_BETWEEN_REQUESTS`, `MAX_RESULTS_PER_PAGE`, `MAX_PAGES`, `OUTPUT_DIR`, `DB_PATH`, `SITES`

```python
# config/settings.py — минимальный контракт
DEFAULTS = {
    "SLEEP_BETWEEN_REQUESTS": 2.0,
    "MAX_RESULTS_PER_PAGE": 50,
    "MAX_PAGES": 100,
    "OUTPUT_DIR": "output",
    "DB_PATH": "data/categories.db",
}
```

### 0.3 База данных

- [ ] `db/category_db.py` — класс `CategoryDB`
- [ ] Метод `init_schema()` — CREATE TABLE `categories` + `regions`
- [ ] Заглушки `load_categories_for_site`, `save_categories_for_site` (реализация в Phase 1)

См. [architecture/03-database.md](../architecture/03-database.md).

### 0.4 GUI shell

- [ ] `ui/main_window.py` — `QMainWindow`, `QTabWidget`
- [ ] Вкладка Checko — layout с placeholder-кнопками
- [x] Одна вкладка Checko (Kontur не входит в scope)
- [ ] Статус-бар, меню «Выход»

См. [architecture/02-gui-architecture.md](../architecture/02-gui-architecture.md).

### 0.5 WebDriver factory

- [ ] `parsers/webdriver_factory.py` — `create_chrome_driver(options=None)`
- [ ] Selenium Manager (встроен в Selenium 4.6+) — без ручного chromedriver
- [ ] Smoke: открыть `about:blank`, закрыть

### 0.6 Base parser

- [ ] `parsers/base_parser.py` — ABC с методами:
  - `fetch_categories() -> list[dict]`
  - `run_task(params: TaskParams) -> list[dict]`
- [ ] `parsers/models.py` — `TaskParams`, `CompanyRecord` dataclasses

### 0.7 Точка входа

- [ ] `main.py` — `QApplication`, `MainWindow`, `sys.exit(app.exec())`

---

## Критерии завершения Phase 0

| # | Проверка |
|---|----------|
| 1 | `python main.py` открывает окно с двумя вкладками |
| 2 | Создаётся `data/categories.db` с таблицей `categories` |
| 3 | `create_chrome_driver()` успешно на целевой ОС |
| 4 | Настройки читаются из `settings.json` с fallback на дефолты |

---

## Риски

| Риск | Действие |
|------|----------|
| Chrome не установлен у пользователя | Документировать требование; Phase 4 — проверка при старте |
| PySide6 на Apple Silicon | Тест на macOS arm64 в Phase 0 |

---

## Артефакты

- Runnable GUI без парсинга
- Пустая БД
- Документированный запуск в корневом README

**Следующий шаг:** [Phase 1 — MVP Checko](./phase-1-mvp-checko.md)
