# Архитектура: парсер Kontur Compass

## URL (Q5)

| Этап | URL | Описание |
|------|-----|----------|
| До входа | `https://kontur.ru/compass` | Пользователь **не** авторизован; Selenium открывает эту страницу |
| После входа | `https://compass.kontur-f.ru` | Логин и 2FA пройдены; здесь работает парсинг |

**Авторизация:** полностью **ручная в браузере**. Приложение credentials **не хранит и не вводит**.

---

## Класс `KonturCompassParser`

```python
class KonturCompassParser(BaseParser):
    site = "kontur"
    LOGIN_URL = "https://kontur.ru/compass"
    APP_URL_HOST = "compass.kontur-f.ru"

    def ensure_session(self) -> None: ...
    def wait_for_authenticated_app(self, timeout: int = 600) -> None: ...
    def is_session_active(self) -> bool: ...
    def fetch_categories(self) -> list[dict]: ...
    def run_task(self, params: TaskParams, progress=None) -> list[CompanyRecord]: ...
```

---

## Поток авторизации (ручной вход)

```text
1. ensure_session():
       if is_session_active() → return
       if driver missing → create_chrome_driver()
       driver.get(KONTUR_LOGIN_URL)   # https://kontur.ru/compass
2. GUI: «Войдите в Kontur Compass в браузере (логин, пароль, SMS)»
3. wait_for_authenticated_app(timeout):
       WebDriverWait until URL contains "compass.kontur-f.ru"
       AND search page marker visible (Phase 2 DOM)
4. if timeout → AuthTimeoutError
5. is_session_active() → True
```

### wait_for_authenticated_app — концепт

```python
def wait_for_authenticated_app(self, timeout: int = 600):
    wait = WebDriverWait(self.driver, timeout)
    wait.until(
        EC.all_of(
            EC.url_contains(self.APP_URL_HOST),
            EC.presence_of_element_located((By.CSS_SELECTOR, SELECTORS.SEARCH_PAGE_MARKER)),
        )
    )
```

Selenium **не заполняет** поля логина/пароля. Пользователь проходит весь flow на `kontur.ru` → редирект на `compass.kontur-f.ru`.

### is_session_active

```python
def is_session_active(self) -> bool:
    if not self.driver:
        return False
    return self.APP_URL_HOST in self.driver.current_url
```

---

## Жизненный цикл сессии

| Стратегия | Описание |
|-----------|----------|
| Shared session | Один driver на вкладке Kontur, cookies сохраняются в сессии Chrome |
| Re-auth | URL снова на `kontur.ru/compass` или нет `compass.kontur-f.ru` → повторный `ensure_session()` |

Кнопки «Обновить категории» и «Запустить задачу» вызывают `ensure_session()` при необходимости.

---

## fetch_categories (после входа)

```text
1. ensure_session()  # уже на compass.kontur-f.ru
2. Navigate to search / filters (если не на нужном экране)
3. Extract regions → save_regions_for_site("kontur", ...)
4. Extract categories → save_categories_for_site("kontur", ...)
5. return list
```

Отдельный модуль `KonturFormFiller` — не reuse checko helpers.

---

## run_task

```text
1. ensure_session()
2. apply filters on compass.kontur-f.ru
3. paginate → company_name, okved, category, phones, leaders
4. return list[CompanyRecord]
```

---

## GUI интеграция (Phase 2)

- **Нет** полей login/password
- Статус: «Откройте браузер и войдите…» → «Подключено к Compass»
- При `AuthTimeoutError` — повторить `ensure_session()`

---

## Селекторы (placeholder)

`parsers/selectors/kontur.py`:

```python
SEARCH_PAGE_MARKER = "..."   # элемент на compass.kontur-f.ru
SEARCH_REGION = "..."
# ...
```

Селекторы формы логина на `kontur.ru/compass` **не нужны**.

---

## Ошибки

| Ошибка | Действие |
|--------|----------|
| AuthTimeout | Не произошёл переход на `compass.kontur-f.ru` за timeout |
| Session expired | Redirect обратно на login → повторный `ensure_session()` |
| CAPTCHA | Решение вручную в браузере |

---

## Единый формат выхода

См. [06-json-output.md](./06-json-output.md). Сохранение через «Сохранить как…».

---

## Отличия от checko

| Аспект | checko | Kontur |
|--------|--------|--------|
| Auth | Нет | Ручной вход; два домена |
| Start URL | checko.ru/search/advanced | kontur.ru/compass |
| Work URL | тот же | compass.kontur-f.ru |
| Session | Stateless | Stateful (cookies) |

См. также: [04-parsers-checko.md](./04-parsers-checko.md)
