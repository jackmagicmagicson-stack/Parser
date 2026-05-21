# Архитектура: GUI (PySide6)

## Главное окно

```python
# ui/main_window.py — концепт
from PySide6.QtWidgets import QMainWindow, QTabWidget, QStatusBar

class MainWindow(QMainWindow):
    def __init__(self, category_db):
        super().__init__()
        self.setWindowTitle("Parser — Checko / Kontur Compass")
        self.tabs = QTabWidget()
        self.checko_tab = CheckoTab(category_db)
        self.kontur_tab = KonturTab(category_db)  # stub в MVP
        self.tabs.addTab(self.checko_tab, "Checko")
        self.tabs.addTab(self.kontur_tab, "Kontur Compass")
        self.setCentralWidget(self.tabs)
        self.setStatusBar(QStatusBar())
```

---

## Вкладка сайта (общий паттерн)

Каждая вкладка — `QWidget` с вертикальным layout:

| Элемент | Widget | Привязка |
|---------|--------|----------|
| Категория | `QComboBox` | `category_code` + display `category_name` |
| Регионы | `QListWidget` + `CheckState` или `ExtendedSelection` | `regions: list[str]` |
| Статус | `QComboBox` | `действующее` / `недействующее` / `все` |
| ОКВЭД (фильтр) | `QLineEdit` | CSV кодов для формы поиска |
| Выручка от | `QDoubleSpinBox` + label «млн руб.» | `revenue_min_mln` |
| Выручка до | `QDoubleSpinBox` + label «млн руб.» | `revenue_max_mln` |
| Количество | `QSpinBox` (1 … 10000) | `limit` |
| Обновить категории | `QPushButton` | worker: fetch_categories |
| Запустить задачу | `QPushButton` | worker: run_task |
| Отмена | `QPushButton` | Phase 3 |
| Прогресс | `QProgressBar` (0–100 или indeterminate) | signal progress |
| Статус | `QLabel` | signal progress message |

### Kontur-only (Phase 2)

- Статус сессии: «Ожидание входа в браузере…» / «Сессия активна»
- **Нет** полей login/password — вход только в Chrome

---

## Фоновые задачи

**Проблема:** Selenium блокирует поток → GUI freeze.

**Решение:** `QThreadPool` + `QRunnable` + signals через `QObject` worker bridge.

```python
# ui/workers/parse_worker.py — концепт
from PySide6.QtCore import QObject, QRunnable, Signal, Slot

class WorkerSignals(QObject):
    progress = Signal(int, str)
    finished = Signal(list)
    error = Signal(str)

class ParseWorker(QRunnable):
    def __init__(self, fn, *args, **kwargs):
        super().__init__()
        self.fn = fn
        self.args = args
        self.kwargs = kwargs
        self.signals = WorkerSignals()

    @Slot()
    def run(self):
        try:
            result = self.fn(*self.args, progress=self._emit_progress, **self.kwargs)
            self.signals.finished.emit(result)
        except Exception as e:
            self.signals.error.emit(str(e))

    def _emit_progress(self, pct: int, msg: str):
        self.signals.progress.emit(pct, msg)
```

### Подключение во вкладке

```python
def _run_task(self):
    self.btn_run.setEnabled(False)
    worker = ParseWorker(self.parser.run_task, self._collect_params())
    worker.signals.progress.connect(self._on_progress)
    worker.signals.finished.connect(self._on_finished)
    worker.signals.error.connect(self._on_error)
    QThreadPool.globalInstance().start(worker)
```

**Правило Qt:** обновление виджетов только из main thread — через signals.

---

## Сбор параметров задачи

```python
def _collect_params(self) -> TaskParams:
    regions = [
        item.text()
        for item in self.regions_list.findItems("", Qt.MatchContains)
        if item.checkState() == Qt.Checked
    ]
    return TaskParams(
        site="checko",
        category_code=self.category_combo.currentData(),
        regions=regions,
        status=self.status_combo.currentText(),
        okved_filter=self.okved_edit.text().strip(),
        revenue_min_mln=self.revenue_min_spin.value(),
        revenue_max_mln=self.revenue_max_spin.value(),
        limit=self.limit_spin.value(),
    )
```

`QComboBox` для категорий: `addItem(name, userData=code)`.

### Мультивыбор регионов

- Список регионов загружается из SQLite (`regions`) после «Обновить категории»
- Минимум один регион должен быть выбран — валидация перед запуском задачи
- Альтернатива MVP: `QListWidget` с `setSelectionMode(ExtendedSelection)` без чекбоксов

---

## Загрузка категорий при открытии вкладки

```python
def load_categories(self):
    rows = self.db.load_categories_for_site("checko")
    self.category_combo.clear()
    for row in rows:
        self.category_combo.addItem(row["category_name"], row["category_code"])
```

После «Обновить категории» — тот же метод по signal `categories_updated`.

---

## Прогресс

| Этап | % (пример) |
|------|------------|
| Старт браузера | 5 |
| Заполнение формы | 10 |
| Страница N результатов | 10 + 80 * (collected/limit) |
| Сохранение JSON | 95 |
| Готово | 100 |

При неизвестном total — `QProgressBar.setRange(0, 0)` (indeterminate).

---

## Обработка ошибок в UI

```python
def _on_finished(self, records: list):
    self.btn_run.setEnabled(True)
    path = prompt_save_json_path(self, site="checko")
    if path is None:
        self.status_label.setText("Сохранение отменено")
        return
    save_companies(records, path)
    self.status_label.setText(f"Сохранено: {path}")
    QMessageBox.information(self, "Готово", f"Файл сохранён:\n{path}")

def _on_error(self, message: str):
    self.btn_run.setEnabled(True)
    self.status_label.setText(f"Ошибка: {message}")
    QMessageBox.warning(self, "Ошибка парсинга", message)
```

---

## MVP: заглушка Kontur

```python
class KonturTabStub(QWidget):
    def __init__(self):
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Kontur Compass — Phase 2"))
```

Заменяется на полноценный `KonturTab` в Phase 2 без изменения `MainWindow` API (тот же constructor `category_db`).

---

## Диаграмма

```mermaid
sequenceDiagram
    participant User
    participant Tab as CheckoTab
    participant Pool as QThreadPool
    participant Worker as ParseWorker
    participant Parser as CheckoParser
    participant DB as CategoryDB

    User->>Tab: Запустить задачу
    Tab->>Pool: start(worker)
    Pool->>Worker: run()
    Worker->>Parser: run_task(params)
    Parser-->>Worker: progress(30, "...")
    Worker-->>Tab: signal progress
    Parser-->>Worker: companies[]
    Worker-->>Tab: signal finished
    Tab->>User: QFileDialog «Сохранить как…»
```

См. [04-parsers-checko.md](./04-parsers-checko.md)
