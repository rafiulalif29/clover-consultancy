"""Thread-safe in-memory per-IP sliding window rate limiter."""

import threading
import time
from functools import wraps
from flask import jsonify, request


class RateLimiter:
    """Tracks recent request timestamps per client IP."""

    def __init__(self, max_requests: int, window_seconds: int):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    def is_allowed(self, key: str) -> bool:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            recent = [t for t in self._hits.get(key, []) if t > cutoff]
            if len(recent) >= self.max_requests:
                self._hits[key] = recent
                return False
            recent.append(now)
            self._hits[key] = recent
            return True

    def limit(self, fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            client_ip = request.headers.get("X-Forwarded-For", request.remote_addr or "unknown").split(",")[0].strip()
            if not self.is_allowed(client_ip):
                return (
                    jsonify(
                        {
                            "ok": False,
                            "error": "Too many requests. Please wait a minute and try again.",
                        }
                    ),
                    429,
                )
            return fn(*args, **kwargs)

        return wrapper
