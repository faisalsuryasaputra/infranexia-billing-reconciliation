"""
tests/test_cache.py
Unit test cache in-memory.
"""
import time

from infrastructure.cache import SimpleMemoryCache


def test_cache_set_and_get():
    cache = SimpleMemoryCache(default_ttl=5.0)
    cache.set('key1', {'name': 'AULIANET'})
    assert cache.get('key1') == {'name': 'AULIANET'}


def test_cache_miss_and_delete():
    cache = SimpleMemoryCache(default_ttl=5.0)
    assert cache.get('non_existing') is None
    cache.set('key2', 'temp_value')
    cache.delete('key2')
    assert cache.get('key2') is None


def test_cache_ttl_expiry():
    cache = SimpleMemoryCache(default_ttl=0.1)
    cache.set('expiring_key', 'quick_data')
    assert cache.get('expiring_key') == 'quick_data'
    time.sleep(0.15)
    assert cache.get('expiring_key') is None


def test_per_key_ttl_does_not_change_default():
    """Regresi: set(ttl=...) dulu mengubah TTL default untuk SEMUA key."""
    cache = SimpleMemoryCache(default_ttl=5.0)
    cache.set('short', 1, ttl=0.05)
    cache.set('normal', 2)
    time.sleep(0.1)
    assert cache.get('short') is None
    assert cache.get('normal') == 2
    assert cache.stats()['default_ttl_seconds'] == 5.0


def test_falsy_values_are_cached():
    cache = SimpleMemoryCache(default_ttl=5.0)
    cache.set('empty', [])
    assert cache.get('empty') == []


def test_cache_clear_prefix():
    cache = SimpleMemoryCache(default_ttl=5.0)
    cache.set('olos_list', [1, 2, 3])
    cache.set('olos_count', 3)
    cache.set('templates_list', ['a', 'b'])
    cache.clear_prefix('olos_')
    assert cache.get('olos_list') is None
    assert cache.get('olos_count') is None
    assert cache.get('templates_list') == ['a', 'b']
