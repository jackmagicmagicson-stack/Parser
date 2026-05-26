"""Parallel pool for parsing checko.ru company card pages."""

from __future__ import annotations

import logging
import queue
import threading
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from selenium.common.exceptions import WebDriverException

from parsers.models import CompanyRecord, TaskParams

if TYPE_CHECKING:
    from parsers.checko_parser import CheckoParser

logger = logging.getLogger(__name__)

ProgressCallback = Any  # Callable[[int, str], None] | None


@dataclass
class CardPoolStats:
    captcha_hits: list[str] = field(default_factory=list)
    skipped: int = 0


def resolve_worker_count(settings: dict[str, Any], path_count: int) -> int:
    """Effective parallel Chrome count for card phase."""
    requested = int(settings.get("CARD_PARSER_WORKERS", 1))
    cap = int(settings.get("CARD_PARSER_WORKERS_MAX", 4))
    requested = max(1, min(requested, cap))
    if path_count <= 0:
        return 1
    return max(1, min(requested, path_count))


def collect_company_cards(
    parser: CheckoParser,
    link_paths: list[str],
    params: TaskParams,
    *,
    limit: int,
    progress: ProgressCallback = None,
    settings: dict[str, Any] | None = None,
) -> tuple[list[CompanyRecord], CardPoolStats]:
    """Parse company pages with N worker threads, each with its own WebDriver."""
    settings = settings or parser._settings
    paths = list(link_paths[:limit])
    target = len(paths)
    if target == 0:
        return [], CardPoolStats()

    workers = resolve_worker_count(settings, target)
    stats = CardPoolStats()
    task_queue: queue.Queue[str | None] = queue.Queue()
    for href in paths:
        task_queue.put(href)

    collected: list[CompanyRecord] = []
    seen_names: set[str] = set()
    lock = threading.Lock()
    stop = threading.Event()
    progress_queue: queue.Queue[tuple[int, int]] = queue.Queue()

    def worker_loop(worker_id: int) -> None:
        driver = parser._driver_factory()
        try:
            while True:
                href = task_queue.get()
                try:
                    if href is None:
                        break
                    if stop.is_set():
                        continue
                    with lock:
                        if len(collected) >= limit:
                            stop.set()
                            continue
                    record = parser._parse_company_page(driver, href, params)
                    if record and record.company_name:
                        key = record.company_name.lower()
                        with lock:
                            if key not in seen_names and len(collected) < limit:
                                seen_names.add(key)
                                collected.append(record)
                                progress_queue.put((len(collected), target))
                            if len(collected) >= limit:
                                stop.set()
                except WebDriverException as exc:
                    msg = str(exc)
                    if "CAPTCHA" in msg:
                        logger.warning(
                            "CAPTCHA worker=%s url=%s",
                            worker_id,
                            href,
                        )
                        with lock:
                            if href:
                                stats.captcha_hits.append(href)
                    else:
                        logger.warning(
                            "Skip company worker=%s %s: %s",
                            worker_id,
                            href,
                            exc,
                        )
                    with lock:
                        stats.skipped += 1
                except Exception as exc:
                    logger.warning(
                        "Skip company worker=%s %s: %s",
                        worker_id,
                        href,
                        exc,
                    )
                    with lock:
                        stats.skipped += 1
                finally:
                    task_queue.task_done()
                    if href is not None and not stop.is_set():
                        parser._sleep()
        finally:
            try:
                driver.quit()
            except Exception:
                logger.debug(
                    "Worker %s driver quit failed",
                    worker_id,
                    exc_info=True,
                )

    threads = [
        threading.Thread(target=worker_loop, args=(i + 1,), daemon=True)
        for i in range(workers)
    ]
    for t in threads:
        t.start()

    last_done = 0
    while task_queue.unfinished_tasks > 0:
        try:
            done, total = progress_queue.get(timeout=0.3)
            if done != last_done:
                last_done = done
                pct = 20 + int(75 * done / max(total, 1))
                parser._emit(
                    progress,
                    min(pct, 95),
                    f"Собрано {done} / {total} (пул {workers})",
                )
        except queue.Empty:
            pass

    task_queue.join()
    for _ in range(workers):
        task_queue.put(None)

    for t in threads:
        t.join(timeout=300)

    while True:
        try:
            done, total = progress_queue.get_nowait()
            last_done = done
            pct = 20 + int(75 * done / max(total, 1))
            parser._emit(
                progress,
                min(pct, 95),
                f"Собрано {done} / {total} (пул {workers})",
            )
        except queue.Empty:
            break

    return collected[:limit], stats
