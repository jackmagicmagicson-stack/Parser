# Checko.ru — DOM research

**URL:** https://checko.ru/search/advanced  
**UI:** Quasar q-tree modals + фильтры на `main.select-page` (sidebar `#select-accordion` опционален)  
**Date:** 2026-05-22

## Виды деятельности — модалка `#activity_tree_modal`

1. Клик по `#activity_select_button input.q-field__native` («Все виды деятельности»); fallback — любое readonly-поле с «деятельност» в value.
2. Модалка: `#activity_tree_modal` → `#vue_activity` → `.q-tree.activity-tree`.
3. Сбор: **DFS** — для каждой корневой секции A–U клик только по `.q-tree__arrow` текущего родителя, ожидание детей, обход вглубь до 3 уровней. Без глобального «expand all» по всему дереву.
4. `category_code` = путь (`F`, `F/41`, `F/41.20`).
5. Лимиты: `MAX_ACTIVITY_EXPAND_CLICKS` (800), `MAX_ACTIVITY_NODES` (2000).
6. Если после DFS только буквы верхнего уровня — дополнение через «Быстрый поиск» (01–99, A–U).
7. «Готово» закрывает модалку. Полный прогон ~5–15 мин в видимом Chrome.

Парсер: `parsers/checko_modals.py` → `scrape_activity_tree_modal()`, выбор при задаче: `select_category_paths()` (раскрытие предков по path → чекбокс).

## Регионы — модалка `#region_tree_modal`

1. Клик по полю «Все регионы».
2. q-tree: федеральный округ (раскрыть стрелкой) → субъекты `77 Москва` с `.q-checkbox`.
3. `region_code` = `77`, `region_name` = `Москва`, `district` = название округа.

Парсер: `scrape_region_tree_modal()`, выбор при задаче: `select_regions()`.

## Задача (run_task)

| Параметр | Действие |
|----------|----------|
| `activity_paths` | Модалка **«Вид деятельности»** → DFS expand предков → `.q-checkbox` на узле |
| `regions` | Модалка регионов → раскрыть округа → чекбокс по строке `77 Москва` |
| Выручка | Блок «Финансовая отчётность» → toggle → поля **От** / **До** (рубли, млн×10⁶) |
| Выручка | Блок «Финансовая отчётность» на форме (accordion или inline) → toggle → От/До |
| Статус | `q-toggle` «Только действующие» |

## GUI

- `ActivityAccordion` — заголовок «Вид деятельности», 3 уровня, мультивыбор чекбоксов.
- `RegionAccordion` — округ → список субъектов с чекбоксами (раскройте секцию заголовком).

## Карточка компании

| Поле | DOM |
|------|-----|
| `company_name` | `#cn` |
| `category` | «Вид деятельности», фильтр по выбранным путям |
| `leaders` | Директор + «Учредители» |
