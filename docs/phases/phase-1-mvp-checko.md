# Phase 1 — MVP: Checko.ru

**Цель:** реализовать [MVP](../MVP.md) — полный цикл для checko.ru без Kontur.

**Длительность (оценка):** 5–8 дней  
**Зависит от:** [Phase 0](./phase-0-foundation.md)  
**Архитектура:** [04-parsers-checko.md](../architecture/04-parsers-checko.md), [02-gui-architecture.md](../architecture/02-gui-architecture.md)

**Статус:** реализовано; расширено sidebar-аккордеоном и карточкой `#cn` (2026-05).

---

## Подфазы

### 1.1 Разведка DOM (0.5–1 день)

- [x] Открыть https://checko.ru/search/advanced в Chrome DevTools
- [x] Зафиксировать селекторы в `parsers/selectors/checko.py`
- [x] Заметки в `docs/research/checko-dom.md`

### 1.2 Парсер категорий и регионов

- [x] `CheckoParser.fetch_filters()` — модалки q-tree (виды деятельности, регионы)
- [x] `CheckoParser.fetch_categories()` / `fetch_regions()`
- [x] `CategoryDB.save_categories_for_site("checko", categories)`
- [x] `CategoryDB.save_regions_for_site("checko", regions)`
- [x] Unit-тест save/load (`tests/test_category_db.py`)

### 1.3 GUI вкладка Checko

- [x] `ui/widgets/checko_tab.py` + `site_filter_layout` — 3 карточки, `ActivityAccordion` («Вид деятельности»), `RegionAccordion`
- [x] При старте — `load_categories_for_site("checko")`

### 1.4 Worker и сигналы

- [x] `ui/workers/parse_worker.py` — `progress`, `finished`, `error`
- [x] Кнопки и фильтры disabled на время задачи
- [x] Логи в статус-лейбл и `logs/app.log`

### 1.5 Парсер задачи (run_task)

- [x] `CheckoParser.run_task(TaskParams)` — форма, пагинация, поля компании
- [x] `SLEEP_BETWEEN_REQUESTS`, таймауты

### 1.6 JSON export

- [x] `export/json_exporter.py`
- [x] `QFileDialog.getSaveFileName` в `_on_task_finished`
- [x] Unit-тест (`tests/test_json_exporter.py`)

### 1.7 Интеграция end-to-end

- [x] «Запустить задачу» → worker → parser → Save As → JSON
- [x] «Обновить категории» → worker → `fetch_filters()` → SQLite → refresh UI

### 1.8 Ручное тестирование

| Сценарий | Ожидание |
|----------|----------|
| Первый запуск, пустая БД | Аккордеоны пусты, подсказка «Обновить категории» |
| Обновить категории | ≥1 запись в SQLite, иерархия в аккордеоне |
| Задача limit=5, Москва + МО | JSON с ≤5 объектами |
| Мультивыбор 0 регионов | Блокировка запуска |
| Параллельный клик | Кнопки и фильтры disabled |

---

## Критерии завершения (MVP release)

См. [MVP.md](../MVP.md) — раздел «Критерии приёмки MVP». Проверяются вручную на macOS или Windows.

---

## Технический долг (допустим в MVP)

- Нет кнопки «Отмена» (Phase 3)
- Селекторы могут быть хрупкими
- Нет автотестов Selenium

---

## Deliverables

- Рабочий парсинг checko.ru
- JSON в едином формате
- Документированные селекторы

**Следующий шаг:** [Phase 3 — Enhancements](./phase-3-enhancements.md)
