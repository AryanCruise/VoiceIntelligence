"""Tests for logging configuration and stage latency measurement."""

import logging

import pytest

from voice_intelligence.logging_utils import StageTimer, configure_logging, get_logger


def test_configure_logging_sets_level_and_handler() -> None:
    """configure_logging should attach a stream handler and set the requested level."""
    logger = configure_logging("DEBUG")
    assert logger.level == logging.DEBUG
    assert len(logger.handlers) >= 1

    child = get_logger("test_component")
    assert child.name == "voice_intelligence.test_component"


def test_stage_timer_records_elapsed_ms_and_logs(caplog: pytest.LogCaptureFixture) -> None:
    """StageTimer should populate the timings dictionary and emit a structured log entry."""
    configure_logging("INFO")
    timings: dict[str, float] = {}

    with caplog.at_level(logging.INFO, logger="voice_intelligence"):
        with StageTimer("stt_translate", timings=timings) as timer:
            _ = sum(range(1000))

    assert "stt_translate" in timings
    assert timings["stt_translate"] >= 0.0
    assert timer.elapsed_ms == timings["stt_translate"]
    assert any("stage=stt_translate status=ok duration_ms=" in rec.message for rec in caplog.records)
