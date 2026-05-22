# Checko.ru — DOM research

**URL:** https://checko.ru/search/advanced  
**UI stack:** Bootstrap `#select-accordion`, Quasar (`q-checkbox`, `q-toggle`, `q-field`)  
**Date:** 2026-05-22

## Sidebar filters (`#select-accordion`)

| Section (header text) | Behaviour |
|------------------------|-----------|
| Виды деятельности | Accordion up to **3 levels**; leaf rows use `.q-checkbox` |
| Регион | **2 levels**: federal district → subject (`77 Москва`, …) |
| Финансовая отчётность | Toggle enables revenue inputs; **От** / **До** in rubles |

Parser module: `parsers/checko_sidebar.py`  
Selectors: `parsers/selectors/checko.py`

### Applying filters (task run)

1. Expand section by header keywords.
2. For each selected OKVED path: expand parent nodes → click matching `.q-checkbox`.
3. For each region: expand district → click subject checkbox.
4. Status: global `q-toggle` «Только действующие».
5. OKVED text filter: editable `input.q-field__native` (non-readonly).
6. Revenue: open «Финансовая отчётность» → enable toggle → fill min/max inputs (`млн × 1_000_000` rubles).
7. Click «Применить».

**Multi-region:** if one search cannot combine regions, parser runs per region and dedupes by company name.

Legacy Bootstrap modals remain as **fallback** for cache refresh when sidebar scrape returns empty.

## Company card (`/company/...`)

| JSON field | DOM / logic |
|------------|-------------|
| `company_name` | `h1#cn` |
| `category` | Section «Вид деятельности» — only lines matching `TaskParams.category_paths` |
| `leaders` | Director block + «Учредители» — all FIO (regex) |
| `phones` | `a[href^='tel:']` |
| `okved` | First OKVED code in body text |

Module: `parsers/checko_card.py`

## Cache (SQLite)

- `category_code`: hierarchical path (`F`, `F/41`, `F/41.20`)
- `region_code` / `region_name`; optional `district` during scrape (stripped before save)

## Risks

- SPA may change accordion markup — prefer header text, not fixed indices.
- CAPTCHA / rate limits — abort with user message.
