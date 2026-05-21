# Phase 4 — Distribution (сборка и доставка)

**Цель:** пользователь без установленного Python может запустить приложение на Windows и macOS.

**Длительность (оценка):** 2–4 дня  
**Зависит от:** [Phase 3](./phase-3-enhancements.md) (желательно), минимум Phase 1 для ранней сборки

---

## Задачи

### 4.1 Упаковка приложения

- [ ] Выбор инструмента: **PyInstaller** (рекомендуется) или cx_Freeze
- [ ] Spec-файл: включить PySide6 plugins, `settings.json.example`
- [ ] Иконка приложения (`.ico` / `.icns`) — опционально
- [ ] Сборка:
  - Windows: `--onefolder` или `--onefile` (onefolder проще для отладки)
  - macOS: `.app` bundle, codesign — по необходимости

### 4.2 Зависимость Chrome

Chrome **не** бандлится в приложение.

- [ ] Startup check: наличие Google Chrome в PATH / стандартных путях
- [ ] Дружелюбное сообщение, если Chrome не найден
- [ ] README: минимальная версия Chrome

Selenium Manager скачивает matching chromedriver при первом запуске (нужен интернет).

### 4.3 Структура дистрибутива

```text
Parser-{version}-win64/
├── Parser.exe
├── settings.json.example
└── README.txt

Parser-{version}-macos/
├── Parser.app
├── settings.json.example
└── README.txt
```

При первом запуске создаются рядом с exe/app или в user data:
- `data/categories.db`
- `output/`
- `logs/`

**Решение:** использовать `appdirs` / `platformdirs` для user data dir (рекомендуется для installed apps).

### 4.4 Документация для пользователя

- [ ] `docs/user-guide.md` — установка, первый запуск, ручной вход в Kontur в браузере
- [ ] Troubleshooting: «браузер не открывается», «нет категорий»

### 4.5 CI (опционально)

- [ ] GitHub Actions: lint, unit tests (db, export)
- [ ] Matrix: ubuntu (tests only), windows, macos (manual or self-hosted)

### 4.6 Версионирование

- [ ] `__version__` в `config/` или `pyproject.toml`
- [ ] Changelog `CHANGELOG.md`

---

## Критерии завершения

| # | Проверка |
|---|----------|
| 1 | Чистая VM/машина без Python: приложение стартует после установки Chrome |
| 2 | Checko MVP сценарий работает из собранного бинарника |
| 3 | User guide: вход в Kontur через браузер |

---

## Риски

| Риск | Митигация |
|------|-----------|
| PyInstaller + PySide6 размер | onefolder; документировать ~150MB |
| Gatekeeper на macOS | notarize — отдельный процесс, если нужен публичный релиз |
| Antivirus false positive | code signing на Windows |

---

## Deliverables

- Installable builds Win/Mac
- User guide
- Release checklist
