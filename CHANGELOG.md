# Changelog

## [Unreleased]

### Fixed

- Полная **3-уровневая** иерархия видов деятельности: улучшенный парсинг q-tree (раскрытие + сбор F/41/41.20), UI-группировка по уровням.
- Аккордеон «Вид деятельности»: выбор при кэше только верхнего уровня (A, B, F…); чекбоксы снова рисуются в списке.
- Парсер категорий: дополнительные проходы раскрытия q-tree для вложенных кодов.
- Запуск на macOS: скрипты `scripts/setup.sh` и `scripts/run.sh` (нет `python`/`pip` в PATH по умолчанию).

### Added

- Greenfield Checko-only desktop app: PySide6 GUI, Selenium parser, SQLite cache.
- `ActivityAccordion` for «Вид деятельности» (3 levels), `RegionAccordion`, optional OKVED filter field.
- JSON export with four fields: `company_name`, `category`, `phones`, `leaders`.
- Unit tests for database, JSON export, category paths, company text parsing.
