# Changelog

## [Unreleased]

### Changed

- Поле «Параллельных браузеров» в footer: стрелки ▲▼ как у полей выручки (`StepperSpinField`).
- Настройки воркеров и видимости Chrome в footer Checko (справа от CSV), с persist в `settings.json`.

### Fixed

- CheckoTab: инициализация UI снова в `__init__` (регрессия — виджеты создавались только в `refresh_parser_settings`).

### Added

- Диалог «Настройки → Параметры парсера…»: число параллельных браузеров (1–10) и «Показывать окно браузера»; persist в `settings.json`.
- `save_settings()` / `apply_settings_patch()` в `config/settings.py`; `driver_factory_for_settings()` для headless из настроек парсера.
- Экспорт CSV для импорта лидов Bitrix24 (64 колонки): чекбокс «Также сохранить CSV для Bitrix24» на вкладке Checko; файл `.csv` рядом с JSON.
- Модули `export/bitrix_config.py`, `export/bitrix_validators.py`, `export/csv_exporter.py`; тесты `tests/test_csv_exporter.py`.

### Changed

- CSV Bitrix24: первый ЛПР целиком в колонку «Имя», остальные — в «Комментарий»; из названия лида убран код ОКВЭД.
- Расширен `.gitignore` для GitHub: IDE, Selenium/Chrome, coverage, Windows/macOS артефакты; репозиторий опубликован на GitHub.

## [0.2.0] - 2026-05-26

### Added

- Редизайн GUI по референс-макету: `AppShell` (шапка «Parser.», вкладка Checko), глобальная тема `ui/theme/app.qss`, кастомный `AppStatusBar` (готовность, счётчик кэша БД, часы).
- Декоративная графика шапки: векторный `resources/art/header-lines.svg` (по референсу волн), масштаб от размера заголовка, вправо-вверх.
- Поиск по регионам в карточке «Регионы» (`RegionFlatList.apply_filter`).

### Changed

- Шапка: убраны подзаголовки и вкладка Rusprofile; «Parser.» масштабируется по референсу (~86px при 1024px ширины, ~108px при 1280px).
- Категории ОКВЭД: одна панель прокрутки без вложенных рамок; заголовки секций с отдельным chevron и жирной буквой; placeholder до «Обновить категории».
- Карточки фильтров: лёгкая тень, подчёркивание «Сбросить» при hover.
- Убрано поле «ОКВЭД (фильтр)» из карточки фильтров (отбор только через категории ОКВЭД).
- Карточки «Категории» и «Регионы»: формат секций как в макете, подсветка поиска, accent у выбранных кодов, несколько секций ОКВЭД открыты одновременно; регионы на `QListView`, липкое «Выбрать все».

### Fixed

- Клики по чекбоксам и строкам в категориях/регионах: `ChecklistItemDelegate.editorEvent` переключает состояние; заголовки секций ОКВЭД без `checkable`, чтобы не блокировать раскрытие.
- Отмеченный чекбокс: красный квадрат с белой галочкой в списках и в «Выбрать все» (`resources/icons/checkmark.svg`).
- `RegionFlatList` — плоский список регионов с «Выбрать все»; SVG-иконки в `resources/icons/`.

### Fixed

- JSON-отчёт: `category` — виды деятельности из задания; ЛПР и телефоны с карточки (`#cn`, директор/учредитель, `#contacts`); поле `address`.
- Телефоны в JSON: единый формат **7XXXXXXXXXX** (`79998887777`).
- Несколько регионов: один поиск на checko (все чекбоксы в одной модалке «Готово»), без отдельных прогонов с исчерпанием лимита на первом регионе.
- Заполнение фильтров при задаче: виды деятельности всегда через модалку (не sidebar); чекбокс на найденном узле q-tree.
- Выбор региона: быстрый поиск в `#location_tree_modal`, раскрытие стрелки, чекбокс, «Готово».
- Пагинация: сначала сбор ссылок по всем страницам списка, затем карточки (раньше уход на карточку ломал paginate).
- Пагинация результатов: «с X по Y из Z», `ul.pagination` (sibling / номер / svg).
- Выручка: поля От/До на checko в **рублях** (1 млн в GUI → 1_000_000 в форме).
- Сбор регионов: DFS по каждому корню `#location_tree_modal`; сохранение субъектов без кода `NN`.
- Регион: модалка `#location_tree_modal` / `#location_select_button`; выбор субъекта внутри федерального округа (district из кэша).
- Выручка: аккордеон `#select-accordion` «Финансовая отчетность» — toggle, затем От/До; порядок заполнения: регион → виды деятельности → выручка.
- Кнопка «Применить» в `#lsc #vue`.
- Парсинг видов деятельности: **DFS** по q-tree (клик `.q-tree__arrow` у текущего родителя), без циклического «expand all»; быстрый поиск — fallback.
- Полная **3-уровневая** иерархия в `ActivityAccordion` (секция → подгруппа → чекбоксы ОКВЭД).
- Аккордеон «Вид деятельности»: выбор при кэше только верхнего уровня (A, B, F…); чекбоксы снова рисуются в списке.
- Парсер категорий: дополнительные проходы раскрытия q-tree для вложенных кодов.
- Запуск на macOS: скрипты `scripts/setup.sh` и `scripts/run.sh` (нет `python`/`pip` в PATH по умолчанию).

### Added

- Параллельный пул карточек: `CARD_PARSER_WORKERS` / `CARD_PARSER_WORKERS_MAX`, модуль `parsers/card_pool.py`, лог CAPTCHA по URL.
- Greenfield Checko-only desktop app: PySide6 GUI, Selenium parser, SQLite cache.
- `ActivityAccordion` for «Вид деятельности» (3 levels), optional OKVED filter field.
- JSON export with four fields: `company_name`, `category`, `phones`, `leaders`.
- Unit tests for database, JSON export, category paths, company text parsing.
