# Roadmap — план реализации

## Обзор фаз

```text
Phase 0          Phase 1 (MVP)       Phase 2              Phase 3           Phase 4
Foundation  ──►  Checko + GUI   ──►  Kontur Compass  ──►  Enhancements  ──►  Distribution
  ~2-3 дня         ~5-8 дней           ~5-7 дней            ~3-5 дней          ~2-4 дня
```

Оценки ориентировочные для одного разработчика с учётом разведки DOM на целевых сайтах.

## Зависимости между фазами

```mermaid
flowchart LR
    P0[Phase 0: Foundation]
    P1[Phase 1: MVP Checko]
    P2[Phase 2: Kontur]
    P3[Phase 3: Enhancements]
    P4[Phase 4: Distribution]

    P0 --> P1
    P1 --> P2
    P1 --> P3
    P2 --> P3
    P3 --> P4
```

Phase 2 и часть Phase 3 могут частично идти параллельно после завершения Phase 1, если базовый `BaseParser` и worker-паттерн стабильны.

## Phase 0 — Foundation

**Документ:** [phases/phase-0-foundation.md](./phases/phase-0-foundation.md)

| Deliverable | Описание |
|-------------|----------|
| Репозиторий | Структура каталогов, `.gitignore`, `requirements.txt` |
| Config | `settings.py`, загрузка `settings.json` |
| DB skeleton | Создание SQLite, миграция таблицы `categories` |
| GUI shell | `QMainWindow` + `QTabWidget`, пустые вкладки |
| Base parser | Абстрактный класс, фабрика WebDriver |

**Exit criteria:** приложение запускается, показывает две вкладки, создаёт пустую БД.

---

## Phase 1 — MVP (Checko)

**Документ:** [phases/phase-1-mvp-checko.md](./phases/phase-1-mvp-checko.md)  
**MVP:** [MVP.md](./MVP.md)

| Deliverable | Описание |
|-------------|----------|
| Checko categories | Парсинг и сохранение категорий |
| Checko task | Заполнение формы, пагинация, сбор полей |
| GUI Checko tab | Все контролы фильтров, прогресс, запуск worker |
| JSON export | Сохранение в `output/` |

**Exit criteria:** сценарий из MVP.md выполняется end-to-end на macOS **или** Windows.

---

## Phase 2 — Kontur Compass

**Документ:** [phases/phase-2-kontur-compass.md](./phases/phase-2-kontur-compass.md)

| Deliverable | Описание |
|-------------|----------|
| Auth flow | Ручной вход в браузере + ожидание страницы поиска |
| Categories | Парсинг фильтров Compass → SQLite |
| Task runner | Аналог checko с фильтрами Compass |
| GUI Kontur tab | Полная вкладка, без хранения учётных данных |

**Exit criteria:** после ручного входа в браузере и загрузки страницы поиска пользователь собирает JSON (Save As) с тем же форматом полей.

---

## Phase 3 — Enhancements

**Документ:** [phases/phase-3-enhancements.md](./phases/phase-3-enhancements.md)

| Deliverable | Приоритет |
|-------------|-----------|
| Отмена задачи | Высокий |
| Retry / resume при обрыве | Средний |
| Экспорт CSV/Excel | Средний |
| Пресеты фильтров | Низкий |
| Улучшенное логирование и история задач | Средний |
| Валидация входных параметров в GUI | Высокий |

**Exit criteria:** стабильная эксплуатация двумя источниками без «зависших» потоков.

---

## Phase 4 — Distribution

**Документ:** [phases/phase-4-distribution.md](./phases/phase-4-distribution.md)

| Deliverable | Описание |
|-------------|----------|
| PyInstaller / cx_Freeze | Сборка бинарников |
| Chrome dependency | Инструкция / bundling policy |
| CI smoke | Автопроверка импортов и unit-тестов БД |

**Exit criteria:** пользователь без Python устанавливает приложение по README.

---

## Контрольные точки (milestones)

| # | Milestone | Фаза |
|---|-----------|------|
| M0 | «Hello GUI» — окно с вкладками | 0 |
| M1 | Категории checko в SQLite | 1 |
| M2 | JSON с 10 компаниями checko | 1 |
| M3 | **MVP release** | 1 |
| M4 | Kontur: ручной вход + search page ready | 2 |
| M5 | JSON с Compass | 2 |
| M6 | CSV export + cancel task | 3 |
| M7 | Installers Win/Mac | 4 |

---

## Что нужно закрыть до старта Phase 1

См. [open-questions.md](./open-questions.md).

**Закрыто:** Q1–Q7 (все решения заказчика зафиксированы).

**Остаётся для Phase 1:** DOM-разведка мультивыбора регионов на checko.

**Phase 2:** DOM-разведка UI на `compass.kontur-f.ru` (маркер search page, фильтры).
