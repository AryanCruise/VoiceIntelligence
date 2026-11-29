"""Per-request stage log for graph_app debugging.

Each answer_question run truncates and rewrites:
  graph_app/qa_stage_log.txt
"""

from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_LOCK = threading.Lock()
_LOG_PATH = Path(__file__).resolve().parents[2] / "qa_stage_log.txt"
_active = False


def log_path() -> Path:
    return _LOG_PATH


def begin_run(title: str = "QA RUN") -> Path:
    """Wipe previous log and start a new run (call once per request)."""
    global _active
    with _LOCK:
        _LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        header = (
            f"{'=' * 72}\n"
            f"{title}\n"
            f"started: {stamp}\n"
            f"log_file: {_LOG_PATH}\n"
            f"{'=' * 72}\n\n"
        )
        _LOG_PATH.write_text(header, encoding="utf-8")
        _active = True
    return _LOG_PATH


def stage(name: str, **payload: Any) -> None:
    """Append one stage block with structured fields."""
    if not _active:
        begin_run("QA RUN (auto-started)")
    lines = [f"----- STAGE: {name} -----"]
    for key, value in payload.items():
        lines.append(f"[{key}]")
        lines.append(_format(value))
        lines.append("")
    lines.append("")
    text = "\n".join(lines)
    with _LOCK:
        with _LOG_PATH.open("a", encoding="utf-8") as fh:
            fh.write(text)


def end_run(summary: str = "") -> None:
    with _LOCK:
        with _LOG_PATH.open("a", encoding="utf-8") as fh:
            fh.write(f"{'=' * 72}\n")
            fh.write(f"END RUN {datetime.now(timezone.utc).isoformat()}\n")
            if summary:
                fh.write(summary + "\n")
            fh.write(f"{'=' * 72}\n")


def _format(value: Any) -> str:
    if value is None:
        return "(none)"
    if isinstance(value, str):
        return value if value.strip() else "(empty string)"
    if isinstance(value, (int, float, bool)):
        return str(value)
    try:
        return json.dumps(value, indent=2, ensure_ascii=False, default=str)
    except TypeError:
        return repr(value)
