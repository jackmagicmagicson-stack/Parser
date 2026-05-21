# Документация проекта Parser

Десктопное Python-приложение с GUI (PySide6) для сбора данных о компаниях с сайтов **checko.ru** и **kontur.ru/compass** через Selenium.

---

## Для согласования с заказчиком / ревьюером

| Документ | Назначение |
|----------|------------|
| **[Согласование.md](./Согласование.md)** | **Основной документ для отправки на согласование** (v1.0) |
| [КАК-ОТПРАВИТЬ-НА-СОГЛАСОВАНИЕ.md](./КАК-ОТПРАВИТЬ-НА-СОГЛАСОВАНИЕ.md) | Инструкция: ZIP, PDF, сопроводительное письмо |

> Ревьюеру достаточно прочитать **Согласование.md** (разделы 1–13) и заполнить **лист согласования** (раздел 14).

---

## Навигация (полный комплект)

| Документ | Назначение |
|----------|------------|
| [ТЗ.md](./ТЗ.md) | Исходное техническое задание |
| [MVP.md](./MVP.md) | Минимально жизнеспособный продукт: scope, критерии приёмки |
| [roadmap.md](./roadmap.md) | Общий план фаз, зависимости, оценки |
| [open-questions.md](./open-questions.md) | Согласованные решения Q1–Q10 |

### Фазы реализации

| Фаза | Документ | Результат |
|------|----------|-----------|
| 0 | [phases/phase-0-foundation.md](./phases/phase-0-foundation.md) | Каркас проекта, зависимости, конфиг |
| 1 | [phases/phase-1-mvp-checko.md](./phases/phase-1-mvp-checko.md) | Рабочий парсинг checko.ru + базовый GUI |
| 2 | [phases/phase-2-kontur-compass.md](./phases/phase-2-kontur-compass.md) | Kontur Compass, ручной вход |
| 3 | [phases/phase-3-enhancements.md](./phases/phase-3-enhancements.md) | Логирование, экспорт, UX, устойчивость |
| 4 | [phases/phase-4-distribution.md](./phases/phase-4-distribution.md) | Сборка под Windows/macOS |

### Архитектура

| Документ | Тема |
|----------|------|
| [architecture/01-stack-and-structure.md](./architecture/01-stack-and-structure.md) | Стек, структура каталогов, модули |
| [architecture/02-gui-architecture.md](./architecture/02-gui-architecture.md) | PySide6, вкладки, потоки, сигналы |
| [architecture/03-database.md](./architecture/03-database.md) | SQLite, categories, regions |
| [architecture/04-parsers-checko.md](./architecture/04-parsers-checko.md) | Сценарий парсинга checko.ru |
| [architecture/05-parsers-kontur.md](./architecture/05-parsers-kontur.md) | Сценарий парсинга Kontur Compass |
| [architecture/06-json-output.md](./architecture/06-json-output.md) | Формат результата, Save As |
| [architecture/07-config-and-security.md](./architecture/07-config-and-security.md) | Настройки, безопасность |

## Рекомендуемый порядок чтения

**Для ревьюера:** [Согласование.md](./Согласование.md) → при необходимости [MVP.md](./MVP.md), [open-questions.md](./open-questions.md).

**Для разработчика:**

1. [ТЗ.md](./ТЗ.md) — контекст
2. [Согласование.md](./Согласование.md) — утверждённый scope
3. [MVP.md](./MVP.md) — первая поставка
4. [roadmap.md](./roadmap.md) — фазы
5. Архитектура и phases/ — по мере реализации

## Статус документации

| Раздел | Статус |
|--------|--------|
| Согласование v1.0 | 📤 На согласовании |
| ТЗ | ✅ Исходный |
| MVP, Roadmap, Architecture | ✅ Согласовано с заказчиком |
| Решения Q1–Q10 | ✅ Закрыты |
