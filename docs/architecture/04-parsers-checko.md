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
1. _fill_form via sidebar:
   - select_category_paths
   - select_regions
   - status toggle, okved field
   - set_financial_revenue (секция «Финансовая отчётность»)
2. «Применить»
3. collect /company/ links, pagination
4. per company: parse #cn, activities filtered by category_paths, leaders
5. multi-region: отдельный прогон + dedupe по имени
```

---

## CompanyRecord

| Поле | Источник |
|------|----------|
| `company_name` | `#cn` |
| `category` | «Вид деятельности», фильтр по `category_paths` |
| `leaders` | директор + учредители |
| `phones` | `tel:` ссылки |
| `okved` | regex по body |

См. [docs/research/checko-dom.md](../research/checko-dom.md).
