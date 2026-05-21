# Phase 1 — MVP: Checko.ru

**Цель:** реализовать [MVP](../MVP.md) — полный цикл для checko.ru без Kontur.

**Длительность (оценка):** 5–8 дней  
**Зависит от:** [Phase 0](./phase-0-foundation.md)  
**Архитектура:** [04-parsers-checko.md](../architecture/04-parsers-checko.md), [02-gui-architecture.md](../architecture/02-gui-architecture.md)

---

## Подфазы

### 1.1 Разведка DOM (0.5–1 день)

**Q1–Q3 закрыты** — см. [open-questions.md](../open-questions.md). Остаётся разведка **реализации** мультивыбора регионов на форме checko.

- [ ] Открыть https://checko.ru/search/advanced в Chrome DevTools
- [ ] Зафиксировать селекторы в `parsers/selectors/checko.py`:
  - список категорий / ОКВЭД
  - **мультивыбор регионов** (виджет, чекбоксы)
  - статус (действующее/недействующее)
  - выручка от/до (**единицы на сайте** — сверить с вводом в млн)
  - кнопка поиска
  - карточка компании: `okved`, `category`, телефоны, руководство
- [ ] Записать скриншоты/заметки в `docs/research/checko-dom.md` (опционально)

### 1.2 Парсер категорий и регионов

- [ ] `CheckoParser.fetch_categories()`:
  1. `driver.get(ADVANCED_SEARCH_URL)`
  2. wait for filter container
  3. extract categories: `[{category_code, category_name}, ...]`
  4. extract regions: `[{region_code, region_name}, ...]`
- [ ] `CategoryDB.save_categories_for_site("checko", categories)`
- [ ] `CategoryDB.save_regions_for_site("checko", regions)`
- [ ] Unit-тест save/load (без Selenium)

### 1.3 GUI вкладка Checko

- [ ] `ui/widgets/checko_tab.py`:
  - QPushButton: «Обновить категории», «Запустить задачу»
  - QComboBox: категории (из SQLite)
  - **QListWidget**: регионы с мультивыбором (из SQLite)
  - QComboBox: статус
  - QLineEdit: ОКВЭД фильтр (CSV)
  - **QDoubleSpinBox × 2**: выручка от/до (**млн руб.**)
  - QSpinBox: количество компаний
  - QProgressBar + QLabel: статус
- [ ] При старте вкладки — `load_categories_for_site("checko")` → заполнить ComboBox

### 1.4 Worker и сигналы

- [ ] `ui/workers/parse_worker.py`:
  - `ParseWorker(QRunnable)` с сигналами через `QObject` bridge
  - Сигналы: `progress(int, str)`, `finished(list)`, `error(str)`
- [ ] Кнопки дизейблятся на время задачи
- [ ] Логи в статус-лейбл и `logs/app.log`

### 1.5 Парсер задачи (run_task)

- [ ] `CheckoParser.run_task(TaskParams)`:
  1. Открыть advanced search
  2. Заполнить форму по параметрам
  3. Submit, дождаться выдачи
  4. Цикл по страницам до `limit` или `MAX_PAGES`
  5. Для каждой компании: name, **okved**, category, phones, leaders
  6. `time.sleep(SLEEP_BETWEEN_REQUESTS)` между переходами
- [ ] Обработка пустой выдачи и таймаутов (`WebDriverWait`)

### 1.6 JSON export

- [ ] `export/json_exporter.py` — `save_companies(records, path)`
- [ ] Формат: [architecture/06-json-output.md](../architecture/06-json-output.md)
- [ ] **QFileDialog.getSaveFileName** в `_on_finished` (main thread)

### 1.7 Интеграция end-to-end

- [ ] Связать кнопку «Запустить задачу» → worker → parser → Save As → JSON → QMessageBox
- [ ] Кнопка «Обновить категории» → worker → fetch_categories → refresh ComboBox

### 1.8 Ручное тестирование

| Сценарий | Ожидание |
|----------|----------|
| Первый запуск, пустая БД | ComboBox пуст, подсказка «Обновите категории» |
| Обновить категории | ≥1 запись в SQLite, ComboBox заполнен |
| Задача limit=5, Москва + МО | JSON с ≤5 объектами, поля incl. `okved` + `category` |
| Мультивыбор 0 регионов | Блокировка запуска, сообщение в GUI |
| Неверный ОКВЭД | Сообщение об ошибке или пустой результат |
| Параллельный клик | Кнопки disabled, нет второго браузера |

---

## Критерии завершения (MVP release)

Все пункты из [MVP.md](../MVP.md) — раздел «Критерии приёмки MVP».

---

## Технический долг (допустим в MVP)

- Нет кнопки «Отмена» (Phase 3)
- Селекторы могут быть хрупкими — вынести в один файл
- Нет автотестов Selenium (только ручные)

---

## Deliverables

- Рабочий парсинг checko.ru
- JSON в едином формате
- Документированные селекторы

**Следующий шаг:** [Phase 2 — Kontur Compass](./phase-2-kontur-compass.md)
