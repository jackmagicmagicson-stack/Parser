# Архитектура: конфигурация, безопасность, кроссплатформенность

## settings.json

Пример `settings.json.example`:

```json
{
  "SLEEP_BETWEEN_REQUESTS": 2.0,
  "MAX_RESULTS_PER_PAGE": 50,
  "MAX_PAGES": 100,
  "OUTPUT_DIR": "output",
  "DB_PATH": "data/categories.db",
  "DEFAULT_LIMIT": 50,
  "DEFAULT_STATUS": "действующее",
  "DEFAULT_REVENUE_MIN": 0,
  "DEFAULT_REVENUE_MAX": 0,
  "REVENUE_UNIT": "mln",
  "KONTUR_LOGIN_TIMEOUT_SEC": 600,
  "LOG_LEVEL": "INFO",
  "LOG_FILE": "logs/app.log",
  "CHROME_HEADLESS": false
}
```

GUI подставляет дефолты в SpinBox/ComboBox при старте. Выручка — **млн руб.** (`REVENUE_UNIT`: `"mln"`).

### Параметры парсера в GUI

Меню **«Настройки → Параметры парсера…»** (`ui/dialogs/settings_dialog.py`):

| Параметр | Ключ в JSON | Поведение |
|----------|-------------|-----------|
| Параллельных браузеров | `CARD_PARSER_WORKERS`, `CARD_PARSER_WORKERS_MAX` | 1–10; оба ключа синхронизируются при сохранении |
| Показывать окно браузера | `CHROME_HEADLESS` | снятая галочка → headless |

Сохранение: `save_settings()` → `settings.json`. Применяется к **следующей** задаче (`CheckoParser` пересоздаётся). Во время busy пункт меню отключён.

---

## Selenium + Chrome (Windows / macOS)

| Платформа | Примечание |
|-----------|------------|
| Windows | Chrome в Program Files; Selenium Manager |
| macOS Intel/ARM | Google Chrome.app; PySide6 universal wheel |

```python
# Рекомендуется: без webdriver-manager, Selenium 4.6+ Manager встроен
driver = webdriver.Chrome(options=options)
```

Опции:

```python
options.add_argument("--disable-blink-features=AutomationControlled")
options.add_argument("--window-size=1280,900")
# headless только если CHROME_HEADLESS=true (не для 2FA)
```

---

## Задержки и лимиты

| Параметр | Назначение |
|----------|------------|
| `SLEEP_BETWEEN_REQUESTS` | Пауза между page/company actions |
| `MAX_RESULTS_PER_PAGE` | Ожидаемый размер выдачи (для прогресса) |
| `MAX_PAGES` | Предохранитель от бесконечной пагинации |
| `CARD_PARSER_WORKERS` | Параллельных Chrome при разборе карточек (GUI или JSON) |
| `CHROME_HEADLESS` | Скрытый режим Chrome (`true` = без окна) |

---

## Безопасность и compliance

### Принципы

- Не обходить CAPTCHA
- Не автоматизировать ввод SMS 2FA
- Адекватные паузы, один последовательный worker на сайт
- Соблюдение robots/ToS — ответственность оператора; технически — без агрессивного параллелизма

### Секреты

| Данные | Хранение |
|--------|----------|
| Kontur password | Не хранится; вход только в браузере |
| settings.json | Без паролей |

### Логирование

```python
import logging
logging.basicConfig(
    level=settings["LOG_LEVEL"],
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler(settings["LOG_FILE"], encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
```

Redact: не логировать password, token, полные cookie.

---

## Кроссплатформенные пути

```python
from pathlib import Path

def ensure_app_dirs(settings: dict) -> None:
    for key in ("OUTPUT_DIR", "DB_PATH", "LOG_FILE"):
        path = Path(settings[key] if key != "DB_PATH" else settings["DB_PATH"])
        if key == "DB_PATH":
            path.parent.mkdir(parents=True, exist_ok=True)
        elif key == "LOG_FILE":
            path.parent.mkdir(parents=True, exist_ok=True)
        else:
            path.mkdir(parents=True, exist_ok=True)
```

Phase 4: `platformdirs.user_data_dir("Parser", "MITA")` для writable paths в installed bundle.

---

## Логирование задач (Phase 3)

Структурированные события:

```text
task_start site=checko limit=50
task_progress collected=10 page=1
task_end count=50 duration_sec=120 output=output/checko_....json
task_error error=TimeoutException
```

---

## Масштабируемость (будущее)

| Улучшение | Описание |
|-----------|----------|
| Checko API | Замена `CheckoParser` на API client, тот же `CompanyRecord` |
| Очередь задач | Несколько задач в queue (один driver per site) |
| Plugin parsers | Registry `PARSERS = {"checko": CheckoParser, ...}` |
| Selector hotfix | JSON override без redeploy |

---

## Чеклист перед релизом

- [ ] Chrome installed check
- [x] `.gitignore` для data/output/logs, `.venv/`, секретов и runtime-артефактов
- [ ] `settings.json.example` без секретов
- [ ] README: системные требования Win/macOS
- [ ] User guide для ручного входа в Kontur через браузер

См. [Phase 4](../phases/phase-4-distribution.md)
