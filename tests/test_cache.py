"""
tests/test_cache.py
Unit tests for in-memory cache system: set, get, TTL expiration, delete, and prefix clearance.
"""

import time
from infrastructure.cache import SimpleMemoryCache

def test_cache_set_and_get():
    cache = SimpleMemoryCache(default_ttl=5.0)
    cache.set('key1', {'name': 'AULIANET', 'area': 'KALIMANTAN'})
    val = cache.get('key1')
    assert val is not None
    assert val['name'] == 'AULIANET'
    assert val['area'] == 'KALIMANTAN'

def test_cache_miss_and_delete():
    cache = SimpleMemoryCache(default_ttl=5.0)
    assert cache.get('non_existing') is None

    cache.set('key2', 'temp_value')
    assert cache.get('key2') == 'temp_value'
    cache.delete('key2')
    assert cache.get('key2') is None

def test_cache_ttl_expiry():
    cache = SimpleMemoryCache(default_ttl=0.1)  # 100ms TTL
    cache.set('expiring_key', 'quick_data')
    assert cache.get('expiring_key') == 'quick_data'
    time.sleep(0.15)
    assert cache.get('expiring_key') is None

def test_cache_clear_prefix():
    cache = SimpleMemoryCache(default_ttl=5.0)
    cache.set('olos_list', [1, 2, 3])
    cache.set('olos_count', 3)
    cache.set('templates_list', ['a', 'b'])

    cache.clear_prefix('olos_')
    assert cache.get('olos_list') is None
    assert cache.get('olos_count') is None
    assert cache.get('templates_list') == ['a', 'b']
