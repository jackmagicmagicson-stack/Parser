# Архитектура: GUI (PySide6)

## Главное окно

```text
MainWindow
├── AppShell (central)
│   ├── AppHeader — «Parser.» (крупный заголовок), вкладка Checko, `LineArtWidget` (арт из макета, `resources/art/header-lines.svg`, top-right)
│   └── CheckoTab — три карточки + кнопки действий
└── AppStatusBar — готовность, счётчик кэша БД, часы
```

- Тема: [`ui/theme/app.qss`](../../ui/theme/app.qss) + [`ui/theme/loader.py`](../../ui/theme/loader.py), вызов `apply_app_theme(app)` в [`main.py`](../../main.py).
- Иконки и арт: [`resources/icons/`](../../resources/icons/), [`resources/art/header-lines.svg`](../../resources/art/header-lines.svg); загрузка через [`ui/resources.py`](../../ui/resources.py).
---

## Вкладка Checko

| Элемент | Widget | Привязка |
|---------|--------|----------|
| Категории (ОКВЭД) | `ActivityAccordion` (3 уровня, `ChecklistItemDelegate`; пустое состояние до загрузки) | `activity_paths` из SQLite `categories`; поиск в шапке карточки |
| Регионы | `RegionFlatList` (`QListView` + «Выбрать все» над скроллом) | `regions: list[str]`; поиск в шапке карточки (`apply_filter`) |
| Статус | `QComboBox` | `Действующее` / `Недействующее` / `Все` |
| Выручка от/до | `RevenueField` | `revenue_min_mln` / `revenue_max_mln` |
| Количество | `QSpinBox` (1 … 10000) | `limit` |
| Обновить категории | `QPushButton` (secondary) | worker: `fetch_filters` |
| Запустить задачу | `QPushButton` (primary) | worker: `run_task` |
| Прогресс | `QProgressBar` | виден только при `busy` |

**Footer (одна строка, отступ 24px):**

| Элемент | Назначение |
|---------|------------|
| «Также сохранить CSV для Bitrix24» | опциональный экспорт `.csv` рядом с JSON |
| «Параллельных браузеров» + `StepperSpinField` | `CARD_PARSER_WORKERS` (1–10), стрелки ▲▼ как у выручки |
| «Показывать окно браузера» | `CHROME_HEADLESS` (снята галочка = headless) |

Изменения воркеров/браузера сохраняются в `settings.json` сразу; во время задачи footer и **Настройки → Параметры парсера…** недоступны.

Меню **Настройки → Параметры парсера…** — [`ui/dialogs/settings_dialog.py`](../../ui/dialogs/settings_dialog.py), дублирует те же ключи.

Сигналы вкладки для статус-бара: `status_message_changed`, `busy_changed`, `cache_count_changed`.

Счётчик **«Записей в БД»** — `CategoryDB.count_cache_rows("checko")` (сумма строк кэша **категорий + регионов**). Это **не** число компаний в последнем парсинге; результат задачи — в сообщении «Готово: N компаний» и в сохранённом JSON.

---

## Фоновые задачи

**Проблема:** Selenium блокирует поток → GUI freeze.

**Решение:** `QThreadPool` + `QRunnable` + signals через `QObject` worker bridge.

См. [`ui/workers/parse_worker.py`](../../ui/workers/parse_worker.py).

**Правило Qt:** обновление виджетов только из main thread — через signals.

---

## Сбор параметров задачи

`CheckoTab._collect_params()` → `TaskParams` с `activity_paths`, `regions`, `region_specs`, `status` (нижний регистр для парсера), выручка, `limit`.

---

## Прогресс

| Этап | % (пример) |
|------|------------|
| Старт браузера | 5 |
| Заполнение формы | 10 |
| Страница N результатов | 10 + 80 * (collected/limit) |
| Сохранение JSON | 95 |
| Готово | 100 |

При неизвестном total — `QProgressBar.setRange(0, 0)` (indeterminate).

---

## Диаграмма

```mermaid
sequenceDiagram
    participant User
    participant Tab as CheckoTab
    participant Pool as QThreadPool
    participant Worker as ParseWorker
    participant Parser as CheckoParser
    participant DB as CategoryDB

    User->>Tab: Запустить задачу
    Tab->>Pool: start(worker)
    Pool->>Worker: run()
    Worker->>Parser: run_task(params)
    Parser-->>Worker: progress(30, "...")
    Worker-->>Tab: signal progress
    Parser-->>Worker: companies[]
    Worker-->>Tab: signal finished
    Tab->>User: QFileDialog «Сохранить как…»
```

См. [04-parsers-checko.md](./04-parsers-checko.md)
