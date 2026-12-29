# Database caching

Learning evidence for Day 64 system design. Not part of the Chief of Staff
install. The installer does not copy this folder.

Your database usually includes some level of caching in a default
configuration, optimized for a generic use case.

Tweaking these settings for specific usage patterns can further boost
performance.

```
  request
    |
    v
  database (own cache)
    |  usually includes some level of caching
    |
    +-- default configuration
    |     optimized for a generic use case
    |
    +-- tweaking those settings
          for specific usage patterns
          can further boost performance
    |
    v
  reply
```

```python
# Toy database cache settings, not a database. python3 - <<'PY' ... PY
# dicts as stand-ins. no threads, no clock, no randomness.

default = {"caching": "some", "optimized_for": "generic"}  # default configuration
tweaked = dict(default)
tweaked["optimized_for"] = "specific"  # tweaking for a specific usage pattern

for name, settings in (("default", default), ("tweaked", tweaked)):
    print(name, settings["caching"], settings["optimized_for"])
# default some generic
# tweaked some specific
```

Databases often benefit from a uniform distribution of reads and writes
across its partitions. Popular items can skew the distribution, causing
bottlenecks. Putting a cache in front of a database can help absorb
uneven loads and spikes in traffic. See [Caching](../caching/README.md)
and [Database scaling](../database/README.md).

Sources: [donnemartin/system-design-primer](https://github.com/donnemartin/system-design-primer)
(Cache; Cache: Database caching).
