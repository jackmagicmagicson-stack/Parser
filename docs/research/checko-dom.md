# Checko.ru — DOM research (Phase 1)

**URL:** https://checko.ru/search/advanced  
**UI stack:** Quasar (q-field, q-toggle, q-checkbox, Bootstrap modal)  
**Date:** 2026-05-21

## Filter form

| Filter | UI element | Notes |
|--------|------------|-------|
| Виды деятельности | Readonly `input.q-field__native`, value «Все виды деятельности» | Opens modal with OKVED sections **A–U** |
| Регион | Readonly input, value «Все регионы» | Modal with federal districts; click district to expand subjects (`77 Москва`, …) |
| Статус | `q-toggle` «Только действующие» | `aria-checked` true/false |
| ОКВЭД (фильтр) | Editable `input.q-field__native` | CSV codes in one field |
| Выручка | `q-toggle` «Выручка за YYYY год» | Enables min/max numeric inputs |
| Поиск | Button «Применить» | Scroll into view before click |

## Мультивыбор регионов

1. Click readonly region input → modal opens.
2. Expand federal district (click row text, e.g. «Центральный федеральный округ»).
3. Click subject rows (`77 Москва`, `50 Московская область`) — toggles selection.
4. Optional: «Быстрый поиск» in modal to filter by name.
5. Click «Готово».

`TaskParams.regions` uses **region names** as shown in modal (e.g. `Москва`, `Московская область`). Parser matches line text containing the name.

**Fallback:** If multi-region fails, run one search per region and merge results (dedupe by company URL).

## Категории (ComboBox)

Top-level sections **A–U** from activity modal (e.g. `F Строительство`).  
`category_code` = letter (`F`), `category_name` = full line.

Deeper OKVED tree available via `arrow_forward_ios` — MVP uses top-level only.

## Выручка (млн руб. в GUI)

Form inputs accept values in **rubles**. Parser converts:

`value_rub = revenue_*_mln * 1_000_000`

## Результаты поиска

- Companies listed on the same page (sidebar/list), links: `/company/{slug}`.
- ~25 links per page without visible «Далее» in tests; MVP `limit` ≤ 25 per page is safe.
- Pagination: use `.q-pagination` if present; otherwise single page.

## Карточка компании

| JSON field | Source |
|------------|--------|
| `company_name` | `h1` |
| `phones` | `a[href^='tel:']` |
| `okved` | Regex `\d{2}\.\d{1,2}(\.\d{1,2})?` in page text / OKVED blocks |
| `category` | Text after «ОКВЭД» / activity description |
| `leaders` | Lines matching director / руководитель patterns |

## Риски

- Dynamic field IDs (`f_{uuid}`) — use label/value-based locators, not IDs.
- CAPTCHA / 429 — abort with user message.
- Year in revenue toggle label changes annually — match `contains(.,'Выручка за')`.
