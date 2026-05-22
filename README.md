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

- **Checko-only** desktop app (Kontur removed)
- Sidebar-aligned filters: 3-level OKVED accordion, 2-level regions, financial reporting revenue
- Multi-select categories; task clicks matching checkboxes on checko.ru
- Company card: `#cn`, filtered «Вид деятельности», directors + founders
- Background parsing via `ParseWorker`, JSON export, SQLite cache

## Presentation (Track B)

UI aligned to product reference mockup (presentation only; parsers unchanged):

- **Shell:** light `#F0EEEA` frame, white cards, accent `#B21820`
- **Header:** Parser·, Checko tab, curved line art
- **Workspace:** 3-card panel, category search, «Выбрать все» in regions
- **Actions:** outline «↻ Обновить категории», solid «Запустить задачу →»
- **Status:** footer tab status + bar (ready message, DB row count, clock)

See `docs/reference-alignment.md` for checklist.

Phase 1 parsing logic unchanged (`ParseWorker`, `CheckoParser`, signals)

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
