#!/usr/bin/env python3
"""memoize - Decorator-based memoization with LRU, TTL, and key functions."""
import sys, time
from collections import OrderedDict
from functools import wraps

def memoize(maxsize=128, ttl=None, key=None):
    def decorator(func):
        cache = OrderedDict()
        expiry = {}
        stats = {"hits": 0, "misses": 0}
        @wraps(func)
        def wrapper(*args, **kwargs):
            k = key(*args, **kwargs) if key else (args, tuple(sorted(kwargs.items())))
            now = time.monotonic()
            if k in cache:
                if ttl and expiry.get(k, 0) < now:
                    del cache[k]; expiry.pop(k, None)
                else:
                    cache.move_to_end(k)
                    stats["hits"] += 1
                    return cache[k]
            stats["misses"] += 1
            result = func(*args, **kwargs)
            cache[k] = result
            if ttl: expiry[k] = now + ttl
            while len(cache) > maxsize:
                old = next(iter(cache))
                del cache[old]; expiry.pop(old, None)
            return result
        wrapper.cache = cache
        wrapper.stats = stats
        wrapper.clear = lambda: (cache.clear(), expiry.clear())
        return wrapper
    return decorator

def test():
    calls = [0]
    @memoize(maxsize=3)
    def fib(n):
        calls[0] += 1
        if n < 2: return n
        return fib(n-1) + fib(n-2)
    assert fib(10) == 55
    assert calls[0] < 20  # memoized, not 2^10
    calls2 = [0]
    @memoize(maxsize=10, ttl=0.05)
    def slow(x):
        calls2[0] += 1
        return x * 2
    assert slow(5) == 10
    assert slow(5) == 10
    assert calls2[0] == 1
    time.sleep(0.06)
    slow(5)
    assert calls2[0] == 2
    @memoize(maxsize=2)
    def add(a, b): return a + b
    add(1, 2); add(3, 4); add(5, 6)
    assert len(add.cache) == 2
    print("memoize: all tests passed")

if __name__ == "__main__":
    test() if "--test" in sys.argv else print("Usage: memoize.py --test")
