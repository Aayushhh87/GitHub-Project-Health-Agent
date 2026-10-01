from __future__ import annotations

import os
import threading
import time
from collections import defaultdict, deque
from collections.abc import Callable

from starlette.requests import Request
from starlette.responses import JSONResponse, Response


class AnalysisRateLimiter:
    """Small process-local limiter for the public analysis endpoint."""

    def __init__(self) -> None:
        self._requests: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def reset(self) -> None:
        with self._lock:
            self._requests.clear()

    def check(self, client_ip: str) -> int | None:
        if os.getenv("RATE_LIMIT_ENABLED", "false").strip().lower() != "true":
            return None

        per_minute = _positive_int_env("RATE_LIMIT_PER_MINUTE", 5)
        per_hour = _positive_int_env("RATE_LIMIT_PER_HOUR", 30)
        now = time.monotonic()

        with self._lock:
            requests = self._requests[client_ip]
            while requests and requests[0] <= now - 3600:
                requests.popleft()

            minute_count = sum(timestamp > now - 60 for timestamp in requests)
            if minute_count >= per_minute:
                retry_after = max(1, int(requests[-minute_count] + 60 - now))
                return retry_after
            if len(requests) >= per_hour:
                retry_after = max(1, int(requests[0] + 3600 - now))
                return retry_after

            requests.append(now)
        return None


def _positive_int_env(name: str, default: int) -> int:
    try:
        return max(1, int(os.getenv(name, str(default))))
    except ValueError:
        return default


def client_ip(request: Request) -> str:
    if os.getenv("TRUST_PROXY", "false").strip().lower() == "true":
        forwarded = request.headers.get("x-forwarded-for", "")
        if forwarded:
            return forwarded.split(",", 1)[0].strip() or "unknown"
    return request.client.host if request.client else "unknown"


async def rate_limit_analysis(
    request: Request,
    call_next: Callable[[Request], Response],
    limiter: AnalysisRateLimiter,
) -> Response:
    if request.method == "POST" and request.url.path == "/api/analyze":
        retry_after = limiter.check(client_ip(request))
        if retry_after is not None:
            return JSONResponse(
                status_code=429,
                content={
                    "error": "Analysis rate limit exceeded. Please try again later."
                },
                headers={"Retry-After": str(retry_after)},
            )
    return await call_next(request)
