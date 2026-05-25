# Parser

Desktop application for collecting company data from [checko.ru](https://checko.ru) via Selenium + PySide6.

## Requirements

- Python 3.10+
- Google Chrome (for Selenium; used from Phase 1 onward)
- macOS or Windows

## Quick start

```bash
cd /path/to/Parser
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp settings.json.example settings.json   # optional
python main.py
```

## MVP — Checko

- **Checko-only** desktop app (без Kontur)
- **Вид деятельности:** 3-уровневый `ActivityAccordion` + опциональное поле «Код ОКВЭД»
- Регионы: 2-уровневый аккордеон, мультивыбор
- Выручка в **млн руб.**, видимый Chrome (Selenium Manager)
- JSON: `company_name`, `category`, `phones`, `leaders`
- SQLite-кэш видов деятельности и регионов; фоновые задачи `ParseWorker`

## Документация

См. [`docs/README.md`](docs/README.md) — индекс, MVP, архитектура, DOM-разведка.

## Phase 0

- Project scaffold
- Configuration via `settings.json` (see `settings.json.example`)
- WebDriver smoke test: `python -m parsers.webdriver_factory`

## Tests

```bash
python -m unittest discover -s tests -v
```

## Project layout

```text
config/     settings
db/         SQLite (categories, regions)
parsers/    models, base parser, webdriver factory
ui/         main window and tabs
export/     JSON export (Phase 1)
docs/       specification and architecture
```

Full documentation: [docs/README.md](docs/README.md)

## Git

Local repository only. Do not commit `data/`, `logs/`, `output/`, or `settings.json`.
