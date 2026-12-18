# Query-level caching

Learning evidence for Day 57 system design. Not part of the Chief of Staff
install. The installer does not copy this folder.

Whenever you query the database, hash the query as a key and store the
result to the cache.

Caching improves page load times and can reduce the load on your servers
and databases. In this model, the dispatcher will first lookup if the
request has been made before and try to find the previous result to
return, in order to save the actual execution.

```
  query
    |
    v
  hash(query) as key
    |
    v
  cache ---- hit ----> result
    |
   miss
    |
    v
  database -- store --> cache --> result
```

```python
# Toy query-level cache, not a database. python3 - <<'PY' ... PY
from hashlib import sha256

table = {"name": "ada", "city": "sf"}
cache = {}
incl = {}  # hashed query -> cells that query included

def qkey(q):
    return sha256(q.encode()).hexdigest()[:8]

def query(q, cols):
    k = qkey(q)
    if k in cache:
        print("hit", q, cache[k])
        return cache[k]
    val = ",".join(table[c] for c in cols)
    cache[k] = val
    incl[k] = cols
    print("miss", q, val)
    return val

def change_cell(cell, val):  # drop every cached query that included the cell
    table[cell] = val
    for k in [k for k, cs in incl.items() if cell in cs]:
        del cache[k]
        del incl[k]
    print("changed", cell, "cache", sorted(cache.values()))

query("select name", ["name"])
query("select name", ["name"])
query("select name, city", ["name", "city"])
query("select city", ["city"])
change_cell("name", "eve")
query("select name", ["name"])
query("select city", ["city"])
# miss select name ada
# hit select name ada
# miss select name, city ada,sf
# miss select city sf
# changed name cache ['sf']
# miss select name eve
# hit select city sf
```

This approach suffers from expiration issues: Hard to delete a cached
result with complex queries. If one piece of data changes such as a table
cell, you need to delete all cached queries that might include the changed
cell. See [Caching](../caching/README.md) and
[Caching patterns](../caching-patterns/README.md).

Sources: [donnemartin/system-design-primer](https://github.com/donnemartin/system-design-primer)
(Cache; Cache: Caching at the database query level).
