# Phase 2 — Kontur Compass

**Цель:** вкладка Kontur с **ручным входом в браузере**, категориями в SQLite и сбором компаний в том же JSON-формате, что и Checko.

**Длительность (оценка):** 5–7 дней  
**Зависит от:** [Phase 1](./phase-1-mvp-checko.md)  
**Архитектура:** [05-parsers-kontur.md](../architecture/05-parsers-kontur.md)

---

## Предусловия

- [ ] Q5 закрыт — два URL: login / app (см. [open-questions.md](../open-questions.md))
- [ ] Q6, Q7 закрыты — см. [open-questions.md](../open-questions.md)
- [ ] Есть тестовый аккаунт Kontur Compass
- [ ] Стабильны `ParseWorker`, `CategoryDB`, JSON export + «Сохранить как…» из Phase 1

---

## Задачи

### 2.1 Разведка DOM Compass

- [ ] Маркер search page на **`compass.kontur-f.ru`** (не на kontur.ru)
- [ ] Селекторы: search UI, фильтры, карточки компаний
- [ ] Файл `parsers/selectors/kontur.py` (без селекторов формы логина)

### 2.2 Сессия и ожидание входа

- [ ] `KonturCompassParser.ensure_session()`:
  1. Если `is_session_active()` (URL содержит `compass.kontur-f.ru`) → return
  2. Открыть `KONTUR_LOGIN_URL` (`https://kontur.ru/compass`)
  3. GUI: «Войдите вручную в браузере (логин, пароль, SMS)»
  4. `wait_for_authenticated_app(timeout)` — переход на `compass.kontur-f.ru` + search marker
  5. `AuthTimeoutError` при истечении таймаута
- [ ] `is_session_active()` — проверка cookies/URL/marker
- [ ] **Не** создавать `config/credentials.py`

### 2.3 Категории и регионы Compass

- [ ] `fetch_categories()` после `ensure_session()`
- [ ] `save_categories_for_site("kontur", ...)` + `save_regions_for_site("kontur", ...)`
- [ ] Кнопка «Обновить категории» → worker → `ensure_session()` → парсинг фильтров

### 2.4 GUI вкладка Kontur

- [ ] Заменить заглушку на `kontur_tab.py`
- [ ] Контролы фильтров как у Checko (регионы multi, статус, ОКВЭД, выручка млн, limit)
- [ ] **Без** полей login/password
- [ ] Статус: «Ожидание входа…» / «Сессия активна» / «Ошибка входа»

### 2.5 run_task для Compass

- [ ] `ensure_session()` в начале задачи
- [ ] Установка фильтров (`KonturFormFiller`)
- [ ] Пагинация → `CompanyRecord`
- [ ] Сохранение через **QFileDialog.getSaveFileName** (как Checko)

### 2.6 Обработка ошибок сессии

- [ ] Detect redirect to login mid-task → останов, сообщение «Сессия истекла — войдите снова в браузере»
- [ ] Закрытие driver в `finally` / при закрытии вкладки (опционально)

---

## Критерии завершения

| # | Проверка |
|---|----------|
| 1 | Пользователь входит **только в браузере**; приложение не хранит пароль |
| 2 | Браузер переходит на `compass.kontur-f.ru` после ручного входа |
| 3 | Категории/регионы Compass в SQLite, site=`kontur` |
| 4 | Задача limit=10 → JSON через «Сохранить как…» с теми же ключами, что checko |
| 5 | Повторная задача без перезапуска app, если сессия в driver жива |

---

## Риски

| Риск | Митигация |
|------|-----------|
| Короткий TTL сессии | Повторный `ensure_session()`; сообщение в UI |
| Разная структура фильтров | Отдельный `KonturFormFiller` |
| CAPTCHA / SSO | Ручное прохождение в браузере |

---

## Deliverables

- Вкладка Kontur без хранения credentials
- Парсер с `wait_for_search_page`
- Единый JSON pipeline + Save As

**Следующий шаг:** [Phase 3 — Enhancements](./phase-3-enhancements.md)
