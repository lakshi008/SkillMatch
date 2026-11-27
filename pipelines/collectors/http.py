"""Polite HTTP client: clear User-Agent, a minimum delay between requests, and retries
with exponential backoff on 429/5xx (honouring Retry-After when the server sends it)."""

from __future__ import annotations

import time
from typing import Any

import httpx
from tenacity import (
    retry,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential,
)

from core.config import get_settings
from core.logging import get_logger

log = get_logger(__name__)

RETRYABLE_STATUS = {429, 500, 502, 503, 504}


class RetryableHTTPError(Exception):
    def __init__(self, status: int, retry_after: float | None) -> None:
        super().__init__(f"HTTP {status}")
        self.status = status
        self.retry_after = retry_after


def _is_retryable(exc: BaseException) -> bool:
    return isinstance(exc, RetryableHTTPError | httpx.TransportError)


class PoliteClient:
    """Thin wrapper around httpx.Client. One instance per collector run."""

    def __init__(self, min_delay: float | None = None) -> None:
        s = get_settings()
        self.min_delay = s.request_delay_seconds if min_delay is None else min_delay
        self._last_request = 0.0
        self.requests_made = 0
        self._client = httpx.Client(
            headers={"User-Agent": s.full_user_agent, "Accept": "application/json"},
            timeout=s.request_timeout_seconds,
            follow_redirects=True,
        )

    def _wait_turn(self) -> None:
        elapsed = time.monotonic() - self._last_request
        if elapsed < self.min_delay:
            time.sleep(self.min_delay - elapsed)

    @retry(
        retry=retry_if_exception(_is_retryable),
        wait=wait_exponential(multiplier=2, min=2, max=60),
        stop=stop_after_attempt(5),
        reraise=True,
    )
    def get_json(self, url: str, params: dict[str, Any] | None = None) -> Any:
        self._wait_turn()
        self._last_request = time.monotonic()
        self.requests_made += 1
        resp = self._client.get(url, params=params)
        if resp.status_code in RETRYABLE_STATUS:
            ra = resp.headers.get("Retry-After")
            retry_after = float(ra) if ra and ra.isdigit() else None
            log.warning("GET %s -> %s (will retry)", url, resp.status_code)
            if retry_after:
                time.sleep(min(retry_after, 120))
            raise RetryableHTTPError(resp.status_code, retry_after)
        resp.raise_for_status()
        return resp.json()

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> PoliteClient:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()
