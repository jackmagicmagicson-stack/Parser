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

## Регионы — модалка `#location_tree_modal`

1. Клик `#location_select_button input` («Все регионы»).
2. `#vue_location` → поле **«Быстрый поиск»** → запрос (напр. «Волгоградская»).
3. Клик `.q-tree__arrow` у найденного родителя → чекбокс у субъекта (`.q-tree__node--child`).
4. Для **нескольких** субъектов: повторить шаги 2–3 в той же модалке (очистить быстрый поиск между регионами), затем одна кнопка **«Готово»**.
5. Fallback: раскрытие федерального округа по `district` из кэша.

Парсер: `scrape_region_tree_modal()`, выбор: `select_regions()` (одна сессия модалки на все `regions`).

## Задача (run_task)

| Параметр | Действие |
|----------|----------|
| `activity_paths` | Модалка **«Вид деятельности»** → DFS expand предков → `.q-checkbox` на узле |
| `regions` | `#location_tree_modal` — все выбранные субъекты, один «Готово», один «Применить» |
| Выручка | `#flush-collapse-5` → toggle → От/До в `div.mb-4` (**рубли**: млн из GUI × 10⁶) |
| Применить | `#lsc #vue button.q-btn` «Применить» |
| Статус | `q-toggle` «Только действующие» |

## GUI

- `ActivityAccordion` — заголовок «Вид деятельности», 3 уровня, мультивыбор чекбоксов.
- `RegionAccordion` — округ → список субъектов с чекбоксами (раскройте секцию заголовком).

## Результаты поиска (`/select`, блок `#top`)

1. Счётчик: `#top .select-section div.text-secondary.mb-2` — «Компании с 1 по 25 из 852».
2. **Фаза 1 (на странице списка):** собрать ссылки `/company/` → пагинация → снова ссылки (до `limit`).
3. Пагинация: `ul.pagination` — сосед `li.page-item` после `.active`, номер страницы +1, или стрелка `svg` вперёд.
4. **Фаза 2:** открыть карточки по собранным ссылкам (уход со списка только после сбора всех страниц).

Парсер: `collect_result_links_up_to_limit()` → `_parse_company_page()` для каждой ссылки.

## Карточка компании

| Поле | DOM |
|------|-----|
| `company_name` | `h1#cn` |
| `category` | подписи ОКВЭД из задания (не с карточки) |
| `leaders` | директор (`.flex-grow-1.ms-3`), учредитель (`.mb-3`) |
| `phones` | `section#contacts`, колонка «Телефон» |
| `address` | `#copy-x-address` / «Адрес» в `#contacts` |
