# Parser

Desktop application for collecting company data from [checko.ru](https://checko.ru) via Selenium + PySide6.

## Requirements

- Python 3.10+
- Google Chrome (for Selenium; used from Phase 1 onward)
- macOS or Windows

## Quick start

На macOS часто **нет** команд `python` и `pip` — используйте `python3` / виртуальное окружение.

**macOS / Linux (рекомендуется):**

```bash
cd /path/to/Parser
chmod +x scripts/setup.sh scripts/run.sh
./scripts/setup.sh
./scripts/run.sh
```

**Вручную:**

```bash
cd /path/to/Parser
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp settings.json.example settings.json
python main.py
```

**Windows (PowerShell):**

```powershell
cd C:\path\to\Parser
py -3 -m venv .venv
.\.venv\Scripts\activate
python -m pip install -r requirements.txt
copy settings.json.example settings.json
python main.py
```

## MVP — Checko

- **Checko-only** desktop app (без Kontur)
- **Вид деятельности:** 3-уровневый `ActivityAccordion` + опциональное поле «Код ОКВЭД»
- **Обновить категории:** ~1–2 мин (Chrome откроет модалку и пройдёт по кодам 01–99); в статусе должно быть **сотни+** видов, не ~22
- Регионы: 2-уровневый аккордеон, мультивыбор
- Выручка в **млн руб.**, видимый Chrome (Selenium Manager)
- Параллельная загрузка карточек: `CARD_PARSER_WORKERS` в `settings.json` (по умолчанию 2, макс. `CARD_PARSER_WORKERS_MAX`)
- JSON: `company_name`, `category`, `leaders`, `phones`, `address`
- SQLite-кэш видов деятельности и регионов; фоновые задачи `ParseWorker`

## Документация

См. [`docs/README.md`](docs/README.md) — индекс, MVP, архитектура, DOM-разведка.

## Phase 0

- Project scaffold
- Configuration via `settings.json` (see `settings.json.example`)
- WebDriver smoke test: `.venv/bin/python -m parsers.webdriver_factory` (после `setup.sh`)

## Tests

```bash
.venv/bin/python -m unittest discover -s tests -v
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
