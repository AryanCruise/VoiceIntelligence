"""Structured logging and stage-latency tracking utilities."""

from __future__ import annotations

import logging
import sys
import time
from typing import MutableMapping

LOGGER_NAME = "voice_intelligence"
LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def configure_logging(level: str = "INFO") -> logging.Logger:
    """Configure and return the root package logger without duplicating handlers."""
    logger = logging.getLogger(LOGGER_NAME)
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    logger.setLevel(numeric_level)

    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(numeric_level)
        formatter = logging.Formatter(fmt=LOG_FORMAT, datefmt=DATE_FORMAT)
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    else:
        for handler in logger.handlers:
            handler.setLevel(numeric_level)

    logger.propagate = True
    return logger


def get_logger(component: str | None = None) -> logging.Logger:
    """Return a child logger under the voice_intelligence namespace."""
    if not component:
        return logging.getLogger(LOGGER_NAME)
    return logging.getLogger(f"{LOGGER_NAME}.{component}")


class StageTimer:
    """Context manager that measures elapsed milliseconds for a pipeline stage."""

    def __init__(
        self,
        stage: str,
        timings: MutableMapping[str, float] | None = None,
        logger: logging.Logger | None = None,
    ) -> None:
        self.stage = stage
        self.timings = timings
        self.logger = logger or get_logger("latency")
        self.elapsed_ms: float = 0.0
        self._start: float = 0.0

    def __enter__(self) -> StageTimer:
        self._start = time.perf_counter()
        return self

    def __exit__(self, exc_type: object, exc_val: object, exc_tb: object) -> None:
        self.elapsed_ms = round((time.perf_counter() - self._start) * 1000.0, 2)
        if self.timings is not None:
            self.timings[self.stage] = self.elapsed_ms
        status = "error" if exc_type is not None else "ok"
        self.logger.info(
            "stage=%s status=%s duration_ms=%.2f",
            self.stage,
            status,
            self.elapsed_ms,
        )
