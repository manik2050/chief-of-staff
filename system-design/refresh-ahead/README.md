# Refresh-ahead

Learning evidence for Day 59 system design. Not part of the Chief of Staff
install. The installer does not copy this folder.

You can configure the cache to automatically refresh any recently accessed
cache entry prior to its expiration.

Refresh-ahead can result in reduced latency vs read-through if the cache
can accurately predict which items are likely to be needed in the future.

```
  recently accessed entry
    |
    v
  refresh prior to expiration
    |
    +-- accurate prediction ----> hit served from refreshed entry
    |
    +-- inaccurate prediction --> can result in reduced performance than without refresh-ahead
```

```python
# Toy refresh-ahead cache, not a real cache. python3 - <<'PY' ... PY
# dict cache + dict origin. no threads, no clock, no randomness.
# "prior to expiration" is a label, not a timer.

origin = {"hot": "v1", "other": "x1"}
cache = {}

def store(key):  # cache fill
    cache[key] = origin[key]
    print("store", key, cache[key])

def refresh(key):  # from origin, prior to expiration
    cache[key] = origin[key]
    print("refresh", key, cache[key])

def get(key):
    if key in cache:
        print("hit", key, cache[key])
        return cache[key]
    print("miss", key)
    return None

store("hot")
get("hot")      # recently accessed (hit of v1)
origin["hot"] = "v2"
refresh("hot")  # predict hot is needed; refresh before expiration
get("hot")      # later hit of the refreshed value

refresh("hot")  # predicted refresh is not the item later requested
get("other")
# store hot v1
# hit hot v1
# refresh hot v2
# hit hot v2
# refresh hot v2
# miss other
```

Not accurately predicting which items are likely to be needed in the
future can result in reduced performance than without refresh-ahead. See
[Caching](../caching/README.md),
[Caching patterns](../caching-patterns/README.md), and
[Query-level caching](../query-level-caching/README.md).

Sources: [donnemartin/system-design-primer](https://github.com/donnemartin/system-design-primer)
(Cache; Cache: When to update the cache: Refresh-ahead).
