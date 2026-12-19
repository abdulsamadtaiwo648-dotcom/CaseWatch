"""A small per-client limit for the routes that spend money: Gemini and YarnGPT.

It keeps counts in this server process only. On Vercel each instance counts on its own, so the
limit is a brake on bulk abuse, not an exact quota. Clients are told apart by IP address."""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from typing import Optional

from fastapi import HTTPException, Request


class RateLimiter:
    def __init__(self, limit: int, window_seconds: float):
        self.limit = limit
        self.window = window_seconds
        self._hits: dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str, now: Optional[float] = None) -> bool:
        moment = time.monotonic() if now is None else now
        with self._lock:
            hits = self._hits[key]
            while hits and moment - hits[0] >= self.window:
                hits.popleft()
            if len(hits) >= self.limit:
                return False
            hits.append(moment)
            return True

    def check(self, request: Request) -> None:
        """A FastAPI dependency: refuses with 429 once a client has used up its allowance."""
        forwarded = request.headers.get("x-forwarded-for", "")
        client = forwarded.split(",")[0].strip() or (request.client.host if request.client else "unknown")
        if not self.allow(client):
            raise HTTPException(status_code=429, detail="too many requests; wait a few minutes and try again")
