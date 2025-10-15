"""Very simple in-memory rate limiter (per-process).

NOTE: For multi-instance deployments, replace with Redis-based limiter.
"""
import time
from collections import defaultdict, deque
from typing import Callable, Deque, Dict, Tuple

from fastapi import Depends, HTTPException, Request, status


_windows: Dict[Tuple[str, int], Deque[float]] = defaultdict(deque)


def _current_window_start(window_seconds: int) -> int:
    return int(time.time() // window_seconds)


def rate_limit(max_requests: int, window: int = 60) -> Callable[[Request], None]:
    async def _limiter(request: Request) -> None:
        # Identify caller by API key header + path
        api_key = request.headers.get("x-api-key", "")
        key = (f"{api_key}:{request.url.path}", _current_window_start(window))

        dq = _windows[key]
        now = time.time()
        dq.append(now)

        # Drop events older than this window
        while dq and now - dq[0] > window:
            dq.popleft()

        if len(dq) > max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded",
            )

    return _limiter


