# Parser

Desktop application for collecting company data from [checko.ru](https://checko.ru) and Kontur Compass via Selenium + PySide6.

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

## Phase 1 (current) — MVP Checko

- Full **Checko** tab: filters, «Обновить категории», «Запустить задачу»
- Background parsing via `ParseWorker` (GUI stays responsive)
- JSON export via **Save As** dialog
- Categories and regions cached in SQLite

## Phase 0

- GUI shell with two tabs (Kontur stub — Phase 2)
- Configuration via `settings.json` (see `settings.json.example`)
- WebDriver smoke test: `python -m parsers.webdriver_factory`

## Tests

```bash
python -m unittest tests.test_category_db -v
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
