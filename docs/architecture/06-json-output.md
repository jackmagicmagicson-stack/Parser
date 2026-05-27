# Архитектура: JSON-результат

## Формат (Checko MVP)

Результат задачи — **JSON-массив объектов**. Каждый объект описывает одну компанию.

### Поля объекта

| Поле | Тип | Описание |
|------|-----|----------|
| `company_name` | string | Наименование (`h1#cn`) |
| `category` | string | Виды деятельности из **фильтра задачи** (подписи выбранных ОКВЭД в GUI) |
| `leaders` | array of strings | ФИО ЛПР: директор и учредитель(и) с карточки |
| `phones` | array of strings | Телефоны из `section#contacts`, формат **7XXXXXXXXXX** (11 цифр, напр. `79998887777`) |
| `address` | string | Юридический адрес (`#copy-x-address` или блок «Контакты») |

Поля фильтра задачи (регионы, выручка, коды из аккордеона) в JSON **не включаются**.

### Экспорт

`export/json_exporter.py` вызывает `CompanyRecord.to_export_dict()` — пять ключей из `JSON_EXPORT_FIELDS`.

### Пример

```text
[
  {
    "company_name": "ООО Пример",
    "category": "41.20 Строительство жилых зданий",
    "leaders": ["Иванов Иван Иванович", "Петров Пётр Петрович"],
    "phones": ["+7 (495) 123-45-67"],
    "address": "г. Москва, ул. Пример, д. 1"
  }
]
```

После задачи — `QFileDialog.getSaveFileName`, дефолт `output/checko_YYYYMMDD_HHMMSS.json`.

Опционально (чекбокс на вкладке Checko) — параллельно сохраняется CSV для Bitrix24: см. [07-bitrix-csv-export.md](./07-bitrix-csv-export.md).
