# Application caching

Learning evidence for Day 60 system design. Not part of the Chief of Staff
install. The installer does not copy this folder.

In-memory caches such as Memcached and Redis are key-value stores between
your application and your data storage. Since the data is held in RAM, it
is much faster than typical databases where data is stored on disk.

RAM is more limited than disk, so cache invalidation algorithms such as
least recently used (LRU) can help invalidate 'cold' entries and keep
'hot' data in RAM.

```
  application
      |
      v
  in-memory cache (Memcached or Redis)
  held in RAM
      |
      v
  data storage
  stored on disk
```

```python
# Toy in-memory cache, not Memcached or Redis. python3 - <<'PY' ... PY
storage = {"a": "A", "b": "B", "c": "C"}  # disk stand-in
cache = {}  # RAM key-value stand-in; toy LRU via insert order
CAP = 2  # toy cap so RAM is more limited than disk

def get(k):  # app reads the cache, then data storage
    if k in cache:
        val = cache.pop(k)
        cache[k] = val
        print("hit", k, val)
        return val
    val = storage[k]
    if len(cache) >= CAP:
        cold = next(iter(cache))
        del cache[cold]
        print("evict", cold)
    cache[k] = val
    print("miss", k, val)
    return val

get("a")
get("b")
get("a")
get("c")
get("a")
# miss a A
# miss b B
# hit a A
# evict b
# miss c C
# hit a A
```

Redis has the following additional features: persistence option and
built-in data structures such as sorted sets and lists. There are
multiple levels you can cache that fall into two general categories:
database queries and objects: row level, query-level, fully-formed
serializable objects, fully-rendered HTML. Generally, you should try
to avoid file-based caching, as it makes cloning and auto-scaling more
difficult. See [Caching](../caching/README.md),
[Caching patterns](../caching-patterns/README.md), and
[Query-level caching](../query-level-caching/README.md).

Sources: [donnemartin/system-design-primer](https://github.com/donnemartin/system-design-primer)
(Cache; Cache: Application caching).
