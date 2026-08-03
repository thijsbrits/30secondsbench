"""Retry transient OpenAI API failures with exponential backoff."""

from __future__ import annotations

import random
import sys
import time
from collections.abc import Callable
from typing import TypeVar

from openai import APIConnectionError, APIStatusError, APITimeoutError

T = TypeVar("T")

DEFAULT_ATTEMPTS = 6
BASE_DELAY_S = 1.0
MAX_DELAY_S = 60.0
RETRYABLE_STATUS = frozenset({408, 409, 429})


class TransientAPIError(Exception):
    """Application-level failure that should be retried (e.g. model busy)."""


def is_retryable(exc: BaseException) -> bool:
    if isinstance(exc, TransientAPIError):
        return True
    if isinstance(exc, (APIConnectionError, APITimeoutError)):
        return True
    if isinstance(exc, APIStatusError):
        return exc.status_code in RETRYABLE_STATUS or exc.status_code >= 500
    return False


def retry_after_seconds(exc: BaseException) -> float | None:
    if not isinstance(exc, APIStatusError):
        return None
    raw = exc.response.headers.get("retry-after")
    if raw is None:
        return None
    try:
        return max(0.0, float(raw))
    except ValueError:
        return None


def backoff_seconds(attempt: int, exc: BaseException) -> float:
    hinted = retry_after_seconds(exc)
    if hinted is not None:
        return min(MAX_DELAY_S, hinted)
    delay = min(MAX_DELAY_S, BASE_DELAY_S * (2**attempt))
    return delay + random.uniform(0.0, delay * 0.25)


def with_retries(
    fn: Callable[[], T],
    *,
    label: str = "api",
    attempts: int = DEFAULT_ATTEMPTS,
) -> T:
    if attempts < 1:
        raise ValueError("attempts must be >= 1")

    for attempt in range(attempts):
        try:
            return fn()
        except Exception as exc:
            if not is_retryable(exc) or attempt + 1 >= attempts:
                raise
            delay = backoff_seconds(attempt, exc)
            retries_left = attempts - attempt - 1
            print(
                f"retry {attempt + 1}/{attempts - 1} {label} "
                f"in {delay:.1f}s ({retries_left} left): {exc}",
                file=sys.stderr,
            )
            time.sleep(delay)
    raise RuntimeError("unreachable")
