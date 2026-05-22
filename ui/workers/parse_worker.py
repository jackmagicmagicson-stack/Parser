"""Background worker for Selenium parsing tasks."""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from PySide6.QtCore import QObject, QRunnable, Signal, Slot

logger = logging.getLogger(__name__)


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
            logger.exception("Worker failed: %s", self.fn.__name__)
            self.signals.error.emit(str(exc) or type(exc).__name__)
