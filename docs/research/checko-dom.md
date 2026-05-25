# Checko.ru — DOM research

**URL:** https://checko.ru/search/advanced  
**UI:** Quasar q-tree modals + фильтры на `main.select-page` (sidebar `#select-accordion` опционален)  
**Date:** 2026-05-22

## Виды деятельности — модалка `#activity_tree_modal`

1. Клик по readonly полю «Все виды деятельности» (`input.q-field__native`, value содержит «деятельност»).
2. Модалка: `#activity_tree_modal` → `#vue_activity` → `.q-tree.activity-tree`.
3. Раскрытие уровней: клик по `i.q-tree__arrow` (`arrow_forward_ios`) у `.q-tree__node--parent`.
4. До **3 уровней** иерархии; `category_code` = путь (`F`, `F/41`, `F/41.20` — третий уровень с точкой в коде, один слэш).
5. Парсер раскрывает все секции q-tree (глобально + по каждой букве A–Z), затем собирает узлы в SQLite.
5. «Готово» закрывает модалку.

Парсер: `parsers/checko_modals.py` → `scrape_activity_tree_modal()`.

## Регионы — модалка `#region_tree_modal`

1. Клик по полю «Все регионы».
2. q-tree: федеральный округ (раскрыть стрелкой) → субъекты `77 Москва` с `.q-checkbox`.
3. `region_code` = `77`, `region_name` = `Москва`, `district` = название округа.

Парсер: `scrape_region_tree_modal()`, выбор при задаче: `select_regions()`.

## Задача (run_task)

| Параметр | Действие |
|----------|----------|
| `activity_paths` | Модалка **«Вид деятельности»** → expand tree → клик `.q-checkbox` |
| `regions` | Модалка регионов → expand округа → клик чекбокса субъекта |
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
