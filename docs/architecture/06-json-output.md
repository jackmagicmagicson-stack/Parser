# Архитектура: JSON-результат

## Единый формат для checko и Kontur

Результат задачи — **JSON-массив объектов**. Каждый объект описывает одну компанию.

### Поля объекта

| Поле | Тип | Описание |
|------|-----|----------|
| `company_name` | string | Наименование организации |
| `okved` | string | Код ОКВЭД из карточки компании (например, `41.20`) |
| `category` | string | Текст категории/отрасли **как отображается в карточке** после парсинга |
| `phones` | array of strings | Телефоны (всегда массив при записи) |
| `leaders` | array of strings | ФИО руководителей |

> **Примечание:** поля фильтра задачи (`regions`, выручка в млн) в JSON **не включаются** — только данные компании.

### Dataclass (internal)

```python
@dataclass
class CompanyRecord:
    company_name: str
    okved: str
    category: str
    phones: list[str]
    leaders: list[str]

    def to_dict(self) -> dict:
        return {
            "company_name": self.company_name,
            "okved": self.okved,
            "category": self.category,
            "phones": self.phones,
            "leaders": self.leaders,
        }
```

---

## Текстовый пример результата

Файл `output/checko_20260521_143022.json`:

```text
[
  {
    "company_name": "ООО «СтройКом»",
    "okved": "41.20",
    "category": "Строительство жилых и нежилых зданий",
    "phones": ["+7 (495) 123-45-67", "+7 (495) 765-43-21"],
    "leaders": ["Иванов Иван Иванович", "Петров Пётр Петрович"]
  },
  {
    "company_name": "АО «МосСтрой»",
    "okved": "41.20",
    "category": "Разработка строительных проектов",
    "phones": ["+7 (495) 000-11-22"],
    "leaders": ["Сидоров Сидор Сидорович"]
  }
]
```

`okved` и `category` могут не совпадать дословно: код берётся из структурированного поля карточки, `category` — из человекочитаемого описания на странице.

---

## Экспорт

```python
# export/json_exporter.py
import json
from pathlib import Path

def save_companies(records: list, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = [r.to_dict() if hasattr(r, "to_dict") else r for r in records]
    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return path
```

---

## Именование и сохранение файлов

| Параметр | Значение |
|----------|----------|
| Способ | Диалог **«Сохранить как…»** после завершения задачи |
| Дефолтный каталог | `settings.OUTPUT_DIR` → `output/` |
| Предложенное имя | `{site}_{YYYYMMDD_HHMMSS}.json` |
| Фильтр диалога | `JSON (*.json)` |

### GUI (main thread)

```python
from PySide6.QtWidgets import QFileDialog
from datetime import datetime
from pathlib import Path

def prompt_save_json_path(parent, site: str) -> Path | None:
    default_name = f"{site}_{datetime.now():%Y%m%d_%H%M%S}.json"
    default_dir = str(Path(SETTINGS["OUTPUT_DIR"]))
    path, _ = QFileDialog.getSaveFileName(
        parent,
        "Сохранить результат",
        str(Path(default_dir) / default_name),
        "JSON (*.json)",
    )
    return Path(path) if path else None
```

Worker возвращает `list[CompanyRecord]`; диалог и запись — в `_on_finished` слоте вкладки (не в worker thread).

---

## Метаданные (опционально, Phase 3)

Расширенный формат с обёрткой (breaking change — только если согласовано):

```text
{
  "meta": {"site": "checko", "generated_at": "...", "params": {...}, "count": 50},
  "companies": [ ... ]
}
```

MVP: **плоский массив** без meta (проще для downstream).

---

## CSV mapping (Phase 3)

| JSON | CSV column |
|------|------------|
| company_name | company_name |
| okved | okved |
| category | category |
| phones | phones (`;` joined) |
| leaders | leaders (`;` joined) |

---

## Валидация перед сохранением

- Пропускать записи без `company_name`
- Пустой `okved` → `""` (логировать warning)
- Пустые `phones` / `leaders` → `[]`
- UTF-8, `ensure_ascii=False` для кириллицы
