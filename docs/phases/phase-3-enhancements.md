# Phase 3 — Enhancements (улучшения)

**Цель:** повысить удобство эксплуатации, устойчивость и расширить форматы выгрузки.

**Длительность (оценка):** 3–5 дней  
**Зависит от:** Phase 1 (минимум), Phase 2 (для Kontur-специфики)

---

## Приоритеты

### P0 — Стабильность

#### 3.1 Отмена задачи

- [ ] Кнопка «Отмена» на обеих вкладках
- [ ] Флаг `cancel_requested` в worker
- [ ] Parser проверяет флаг между страницами/компаниями
- [ ] `driver.quit()` при отмене
- [ ] Сигнал `cancelled` → восстановление UI

#### 3.2 Валидация параметров в GUI

- [ ] limit > 0
- [ ] revenue_min ≤ revenue_max (если оба > 0)
- [ ] regions: минимум один выбран
- [ ] ОКВЭД — regex или split CSV
- [ ] Блокировка «Запустить» при пустой категории (если обязательна)

#### 3.3 Улучшенная обработка ошибок

- [ ] Типизированные исключения: `SelectorNotFound`, `AuthTimeout`, `RateLimitSuspected`
- [ ] Retry 1–2 раза при `StaleElementReference`
- [ ] Screenshot on error → `logs/screenshots/`

---

### P1 — Функциональность

#### 3.4 Экспорт CSV / Excel

- [x] `export/csv_exporter.py` — CSV для импорта Bitrix24 (64 колонки, маппинг из JSON Parser)
- [x] Checkbox в GUI: «Также сохранить CSV для Bitrix24»
- [ ] phones/leaders как `;`-joined (generic CSV)
- [ ] Опционально: `openpyxl` для `.xlsx`

#### 3.5 Пресеты фильтров

- [ ] Таблица SQLite `task_presets` (site, name, json_params)
- [ ] ComboBox «Загрузить пресет» / «Сохранить текущие фильтры»

#### 3.6 История задач

- [ ] Таблица `task_runs`: timestamp, site, params_hash, output_path, count, status
- [ ] Панель «Последние задачи» или отдельный диалог

---

### P2 — Качество жизни

#### 3.7 Логирование

- [ ] `logging.config` из settings: level, rotation
- [ ] Structured log: site, action, duration

#### 3.8 Настройки в GUI

- [x] Диалог «Параметры парсера…»: `CARD_PARSER_WORKERS` (1–10), `CHROME_HEADLESS` (показ браузера)
- [x] Persist в `settings.json` (`save_settings`)
- [ ] Дополнительно: sleep, max pages, output dir

#### 3.9 Обновление селекторов без релиза

- [ ] Опционально: `selectors/checko.json` override рядом с settings

---

## Критерии завершения

| # | Проверка |
|---|----------|
| 1 | Отмена останавливает парсинг ≤10 сек |
| 2 | CSV с теми же данными, что JSON |
| 3 | Пресет сохраняется и восстанавливает все поля формы |
| 4 | Логи ротируются, нет секретов в plain text |

---

## Не входит в Phase 3

- API checko (упомянуто в ТЗ как «пока без API»)
- Автоматический 2FA
- Headless по умолчанию

**Следующий шаг:** [Phase 4 — Distribution](./phase-4-distribution.md)
