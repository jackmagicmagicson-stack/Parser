# Архитектура: парсер checko.ru

**URL:** https://checko.ru/search/advanced  
**Авторизация:** не требуется

---

## Класс `CheckoParser`

```python
class CheckoParser(BaseParser):
    site = "checko"

    def fetch_filters(self) -> tuple[list[dict], list[dict]]: ...
    def run_task(self, params: TaskParams, progress=None) -> list[CompanyRecord]: ...
```

Вспомогательные модули:

- `parsers/checko_modals.py` — модалки q-tree (ОКВЭД, регионы), фин. отчётность на форме
- `parsers/checko_card.py` — карточка компании (`#cn`, ЛПР, виды деятельности)
- `parsers/card_pool.py` — параллельная загрузка карточек (`CARD_PARSER_WORKERS`)
- `parsers/category_paths.py` — пути ОКВЭД, сопоставление с задачей

---

## fetch_filters

```text
1. driver.get(/search/advanced)
2. scrape_categories_from_sidebar() — до 3 уровней, category_code = путь (F/41.20)
3. scrape_regions_from_sidebar() — округ → субъект
4. fallback: Bootstrap-модалки, если sidebar пуст
5. return (categories, regions)
```

---

## run_task

`TaskParams`:

```python
category_paths: list[str]   # мультивыбор путей ОКВЭД
regions: list[str]          # имена субъектов
status, okved_filter, revenue_min_mln, revenue_max_mln, limit
```

```text
1. _fill_form (модалки на main):
   - select_category_paths
   - select_regions (все регионы в одной модалке)
   - status toggle, okved field
   - set_financial_revenue (секция «Финансовая отчётность»)
2. «Применить»
3. collect /company/ links, pagination (один Chrome)
4. карточки: при `CARD_PARSER_WORKERS > 1` — пул потоков, у каждого свой Chrome; иначе последовательно на том же driver
5. несколько регионов: `select_regions` отмечает все субъекты в одной `#location_tree_modal`, один «Применить», общая пагинация

Настройки пула: `CARD_PARSER_WORKERS` (по умолчанию 2, в GUI до 10), `CARD_PARSER_WORKERS_MAX` синхронизируется с GUI. CAPTCHA на карточке логируется (`CAPTCHA worker=N url=...`), задача не падает целиком.
```

### Лимит «Количество компаний»

`limit` — **верхняя граница**, не гарантия точного числа записей:

1. **Выдача checko:** собирается `min(limit, total)` ссылок (`info["total"]` на странице результатов). Если по фильтрам на сайте 492 компании, при limit=500 будет не больше 492.
2. **Дедупликация:** при разборе карточек одно `company_name` (без учёта регистра) учитывается один раз.
3. **Пропуски:** CAPTCHA, ошибки Selenium, пустое имя компании — карточка не попадает в результат (см. `card_pool.py`, `stats.skipped`).

---

## CompanyRecord

| Поле | Источник |
|------|----------|
| `company_name` | `#cn` |
| `category` | подписи выбранных видов деятельности в задаче (`activity_labels`) |
| `leaders` | `article#top`: директор (`.flex-grow-1.ms-3`) и учредитель(и) (`.mb-3`) |
| `phones` | `section#contacts`, `tel:` и колонка «Телефон» |
| `address` | `#copy-x-address` / секция «Контакты» |

См. [docs/research/checko-dom.md](../research/checko-dom.md).
