# Архитектура: парсер checko.ru

**URL:** https://checko.ru/search/advanced  
**Авторизация:** не требуется (публичный интерфейс)

---

## Класс `CheckoParser`

```python
class CheckoParser(BaseParser):
    site = "checko"
    BASE_URL = "https://checko.ru/search/advanced"

    def __init__(self, driver_factory=create_chrome_driver, settings=SETTINGS):
        self._driver_factory = driver_factory
        self._settings = settings

    def fetch_categories(self) -> list[dict]: ...
    def run_task(self, params: TaskParams, progress=None) -> list[CompanyRecord]: ...
```

---

## fetch_categories

```text
1. driver = create_chrome_driver()
2. driver.get(BASE_URL)
3. WebDriverWait until filter panel visible
4. locate category/OKVED control (selectors TBD — см. parsers/selectors/checko.py)
5. for each option:
       append {"category_code": value, "category_name": text}
6. driver.quit()
7. return list
```

### Пример Selenium (концепт)

```python
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

wait = WebDriverWait(driver, 20)
select_el = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "select[name='okved']")))
options = select_el.find_elements(By.TAG_NAME, "option")
categories = [
    {"category_code": o.get_attribute("value"), "category_name": o.text.strip()}
    for o in options if o.get_attribute("value")
]
```

*Селекторы уточняются при разведке Phase 1.*

---

## run_task — маппинг параметров

Вход из GUI (пример):

```text
category="Строительство", regions=["Москва", "Московская область"],
status="действующее", okved_filter="41.20",
revenue_min_mln=1, revenue_max_mln=10, limit=50
```

→

```python
checko_parser.run_task(TaskParams(
    site="checko",
    category_code="...",       # из ComboBox
    regions=["Москва", "Московская область"],
    status="действующее",
    okved_filter="41.20",
    revenue_min_mln=1.0,
    revenue_max_mln=10.0,
    limit=50,
))
```

### Шаги run_task

```text
1. Открыть advanced search
2. fill_category / fill_regions / fill_status / fill_okved_filter / fill_revenue
3. Click «Найти» / submit
4. collected = []
5. while len(collected) < limit and pages < MAX_PAGES:
       for each company card/link on page:
           open detail or parse list row
           extract company_name, okved, category, phones, leaders
           append CompanyRecord
           if len(collected) >= limit: break
           sleep(SLEEP_BETWEEN_REQUESTS)
       go next page or break
6. driver.quit()
7. return collected
```

### fill_regions (мультивыбор)

Логика зависит от UI checko (разведка Phase 1):

- чекбоксы в выпадающем списке регионов;
- повторный поиск по одному региону с merge результатов (fallback, если сайт не поддерживает multi).

При fallback: `limit` делится между регионами или применяется глобально к объединённой выдаче — зафиксировать в `docs/research/checko-dom.md`.

### fill_revenue (млн руб.)

```python
def fill_revenue(self, min_mln: float, max_mln: float):
    # GUI и TaskParams уже в миллионах
    self._set_input(REVENUE_MIN_INPUT, str(min_mln))
    self._set_input(REVENUE_MAX_INPUT, str(max_mln))
```

Если форма checko ожидает рубли — умножать на `1_000_000` только на границе парсера.

---

## Извлекаемые поля

| Поле JSON | Источник на странице |
|-----------|----------------------|
| `company_name` | Заголовок карточки / H1 |
| `okved` | Код ОКВЭД (структурированное поле, regex `\d{2}\.\d{1,2}`) |
| `category` | Человекочитаемое название отрасли/вида деятельности в карточке |
| `phones` | Блок контактов; несколько → list |
| `leaders` | Секция «Руководство»; список ФИО |

### Нормализация phones

```python
def normalize_phones(raw: str | list[str]) -> list[str]:
    if isinstance(raw, str):
        raw = [p.strip() for p in raw.replace(";", ",").split(",") if p.strip()]
    return raw
```

---

## Пагинация

- Искать кнопку «Далее» / номера страниц
- Остановка: `limit` достигнут, нет следующей страницы, `MAX_PAGES`
- При ошибке элемента — log + skip company

---

## Селекторы (placeholder)

Файл `parsers/selectors/checko.py`:

```python
OKVED_SELECT = "select[name='okved']"  # TBD
REGION_LIST = "..."                    # TBD — контейнер списка регионов
REGION_CHECKBOX = "..."                # TBD — элемент мультивыбора
STATUS_SELECT = "..."                  # TBD
REVENUE_MIN_INPUT = "..."
REVENUE_MAX_INPUT = "..."
SEARCH_BUTTON = "..."
RESULT_ROW = "..."
NEXT_PAGE = "..."
PHONE_BLOCK = "..."
CARD_OKVED = "..."                     # TBD — код ОКВЭД в карточке
CARD_CATEGORY = "..."                  # TBD — текст категории в карточке
LEADERS_BLOCK = "..."
```

Обновлять после DOM-разведки; не размазывать строки по коду.

---

## Обработка edge cases

| Ситуация | Поведение |
|----------|-----------|
| CAPTCHA | Прервать задачу, сообщить пользователю (не обходить) |
| Пустая выдача | Вернуть `[]`, статус «Ничего не найдено» |
| Stale element | 1 retry, затем skip |
| Timeout | `TimeoutException` → error signal |

---

## Rate limiting

- `time.sleep(self._settings["SLEEP_BETWEEN_REQUESTS"])` между переходами
- Не параллелить несколько driver на checko из одного приложения

См. [06-json-output.md](./06-json-output.md), [07-config-and-security.md](./07-config-and-security.md)
