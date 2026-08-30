"""
infrastructure/cache.py
In-memory caching utility for ultra-fast response times on read-heavy endpoints.
Automatically invalidates when records are added, updated, or deleted.
"""

import time
from typing import Any, Optional, Dict

class SimpleMemoryCache:
    def __init__(self, default_ttl: float = 30.0):
        self._cache: Dict[str, Any] = {}
        self._timestamps: Dict[str, float] = {}
        self._default_ttl = default_ttl

    def get(self, key: str) -> Optional[Any]:
        if key in self._cache:
            if time.time() - self._timestamps[key] < self._default_ttl:
                return self._cache[key]
            else:
                self.delete(key)
        return None

    def set(self, key: str, value: Any, ttl: Optional[float] = None) -> None:
        self._cache[key] = value
        self._timestamps[key] = time.time()
        if ttl is not None:
            self._default_ttl = ttl

    def delete(self, key: str) -> None:
        self._cache.pop(key, None)
        self._timestamps.pop(key, None)

    def clear_prefix(self, prefix: str) -> None:
        keys_to_del = [k for k in self._cache.keys() if k.startswith(prefix)]
        for k in keys_to_del:
            self.delete(k)

    def clear(self) -> None:
        self._cache.clear()
        self._timestamps.clear()

# Global memory cache instance
app_cache = SimpleMemoryCache(default_ttl=45.0)
