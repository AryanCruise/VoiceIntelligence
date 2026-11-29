from __future__ import annotations

import time
from typing import Any, Callable, TypeVar

import httpx

from voice_intelligence.logging_utils import get_logger

logger = get_logger("resilience")

T = TypeVar("T")

RETRYABLE_STATUS_CODES = frozenset({429, 500, 502, 503, 504})


def compute_backoff_delay(
    attempt: int,
    base_delay_s: float = 0.05,
    retry_after_header: str | None = None,
) -> float:
    if retry_after_header:
        try:
            parsed = float(retry_after_header.strip())
            if 0.0 <= parsed <= 2.0:
                return parsed
        except ValueError:
            pass
    return round(base_delay_s * (2 ** max(0, attempt - 1)), 4)


def request_with_retry(
    client: httpx.Client,
    method: str,
    url: str,
    max_attempts: int = 3,
    base_delay_s: float = 0.05,
    **kwargs: Any,
) -> httpx.Response:
    last_exc: Exception | None = None
    response: httpx.Response | None = None

    for attempt in range(1, max(1, max_attempts) + 1):
        try:
            response = client.request(method, url, **kwargs)
            if response.status_code not in RETRYABLE_STATUS_CODES or attempt == max_attempts:
                return response

            delay = compute_backoff_delay(
                attempt=attempt,
                base_delay_s=base_delay_s,
                retry_after_header=response.headers.get("Retry-After"),
            )
            logger.warning(
                "retryable_http_status url=%s status=%d attempt=%d/%d delay_s=%.3f",
                url,
                response.status_code,
                attempt,
                max_attempts,
                delay,
            )
            time.sleep(delay)
        except httpx.TransportError as exc:
            last_exc = exc
            if attempt == max_attempts:
                raise
            delay = compute_backoff_delay(attempt=attempt, base_delay_s=base_delay_s)
            logger.warning(
                "retryable_transport_error url=%s error=%s attempt=%d/%d delay_s=%.3f",
                url,
                exc,
                attempt,
                max_attempts,
                delay,
            )
            time.sleep(delay)

    if response is not None:
        return response
    if last_exc is not None:
        raise last_exc
    raise RuntimeError(f"Request to {url} failed after {max_attempts} attempts")


def call_with_retry(
    fn: Callable[[], T],
    max_attempts: int = 3,
    base_delay_s: float = 0.05,
) -> T:
    for attempt in range(1, max(1, max_attempts) + 1):
        try:
            return fn()
        except Exception as exc:
            status_code = getattr(exc, "status_code", None)
            is_retryable = status_code in RETRYABLE_STATUS_CODES or "429" in str(exc) or "rate limit" in str(exc).lower()
            if not is_retryable or attempt == max_attempts:
                raise
            delay = compute_backoff_delay(attempt=attempt, base_delay_s=base_delay_s)
            logger.warning(
                "retryable_sdk_call attempt=%d/%d status=%s delay_s=%.3f",
                attempt,
                max_attempts,
                status_code,
                delay,
            )
            time.sleep(delay)
    raise RuntimeError("call_with_retry exhausted attempts")
