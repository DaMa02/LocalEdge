"""
Tiny in-memory TTL cache for expensive, idempotent API calls.

Google Places details and reviews are billed per request and rarely change
within a session, so caching them for a few minutes avoids re-paying for the
same place when the user tweaks the radius, re-runs an analysis, or toggles
competitors. The cache is per-process and bounded by TTL; restart clears it.
"""

import time
from typing import Any


# Default time-to-live for cached entries (seconds).
DEFAULT_TTL = 600  # 10 minutes


class TTLCache:
    """A minimal time-bounded key/value store."""

    def __init__(self, ttl: float = DEFAULT_TTL) -> None:
        self._ttl = ttl
        self._store: dict[str, tuple[float, Any]] = {}

    def get(self, key: str) -> Any | None:
        entry = self._store.get(key)
        if entry is None:
            return None
        expires_at, value = entry
        if time.monotonic() > expires_at:
            self._store.pop(key, None)
            return None
        return value

    def set(self, key: str, value: Any) -> None:
        self._store[key] = (time.monotonic() + self._ttl, value)

    def clear(self) -> None:
        self._store.clear()
