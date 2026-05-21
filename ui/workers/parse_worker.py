"""Background worker for Selenium parsing tasks."""

from __future__ import annotations

import traceback
from collections.abc import Callable
from typing import Any

from PySide6.QtCore import QObject, QRunnable, Signal, Slot


class WorkerSignals(QObject):
    progress = Signal(int, str)
    finished = Signal(object)
    error = Signal(str)


class ParseWorker(QRunnable):
    def __init__(self, fn: Callable, *args: Any, **kwargs: Any) -> None:
        super().__init__()
        self.fn = fn
        self.args = args
        self.kwargs = kwargs
        self.signals = WorkerSignals()

    @Slot()
    def run(self) -> None:
        try:

            def _progress(pct: int, msg: str) -> None:
                self.signals.progress.emit(pct, msg)

            self.kwargs.setdefault("progress", _progress)
            result = self.fn(*self.args, **self.kwargs)
            self.signals.finished.emit(result)
        except Exception as exc:
            logger_msg = traceback.format_exc()
            self.signals.error.emit(str(exc) or type(exc).__name__)
            _ = logger_msg
