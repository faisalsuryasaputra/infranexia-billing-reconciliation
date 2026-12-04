"""
infrastructure/cache.py
Cache in-memory sederhana (thread-safe) untuk endpoint baca yang sering dipanggil.

Catatan: cache ini per-proses. Jalankan gunicorn dengan 1 worker (banyak thread),
lihat gunicorn.conf.py; dengan banyak worker, invalidasi di satu worker tidak terlihat
oleh worker lain.
"""
import threading
import time
from typing import Any, Dict, Optional, Tuple


class SimpleMemoryCache:
    def __init__(self, default_ttl: float = 30.0):
        self._entries: Dict[str, Tuple[Any, float]] = {}  # key -> (value, expires_at)
        self._default_ttl = default_ttl
        self._lock = threading.Lock()

    def get(self, key: str) -> Optional[Any]:
        with self._lock:
            entry = self._entries.get(key)
            if entry is None:
                return None
            value, expires_at = entry
            if time.monotonic() >= expires_at:
                del self._entries[key]
                return None
            return value

    def set(self, key: str, value: Any, ttl: Optional[float] = None) -> None:
        """TTL berlaku hanya untuk key ini (tidak mengubah default TTL cache)."""
        expires_at = time.monotonic() + (self._default_ttl if ttl is None else ttl)
        with self._lock:
            self._entries[key] = (value, expires_at)

    def delete(self, key: str) -> None:
        with self._lock:
            self._entries.pop(key, None)

    def clear_prefix(self, prefix: str) -> None:
        with self._lock:
            for k in [k for k in self._entries if k.startswith(prefix)]:
                del self._entries[k]

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()

    def stats(self) -> dict:
        with self._lock:
            return {'entries_count': len(self._entries), 'default_ttl_seconds': self._default_ttl}


# Global memory cache instance
app_cache = SimpleMemoryCache(default_ttl=45.0)


def invalidate_report_caches():
    """Panggil setelah laporan riwayat ditambah/diubah/dihapus."""
    for key in ('history_list', 'analytics_data'):
        app_cache.delete(key)
