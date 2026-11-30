# Database sharding

Learning evidence for Day 48 system design. Not part of the Chief of Staff
install. The installer does not copy this folder.

Sharding distributes data across different databases such that each
database can only manage a subset of the data. Taking a users database as
the primer's example, as the number of users increases, more shards are
added to the cluster.

Similar to federation, sharding can result in less read and write traffic,
less replication, and more cache hits. Index size is also reduced, which
generally improves performance with faster queries. If one shard goes down,
the other shards are still operational, although you will want some form of
replication to avoid data loss. There is no single central master
serializing writes, so you can write in parallel with increased throughput.
Common ways to shard a users table are last-name initial or geography.

Tradeoffs: application logic must work with shards and could produce
complex SQL; data distribution can become lopsided (a set of power users
on a shard could load that shard more than others); rebalancing adds
additional complexity (a consistent-hashing function can reduce how much
data moves); joining data from multiple shards is more complex; sharding
adds more hardware and additional complexity.

When to use: when that users (or similar) subset is growing and you need
to add shards as the primer describes. When not: if you cannot pay those
application, rebalance, join, and hardware costs. The primer lists sharding
among several RDBMS scaling techniques — replication, federation, sharding,
denormalization, and SQL tuning — not as the only lever.

```
  users
    |
    v
  shard key: last-name initial  |  hash(key) % N
    |        |        |        |
    v        v        v        v
  shard-0  shard-1  shard-2  shard-3
  each holds a subset; one down, others can still serve
```

```python
# Toy routing, not a database. python3 - <<'PY' ... PY
import hashlib

keys = []
for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
    n = 20 if c == "S" else 4
    keys.extend(f"{c}{i}" for i in range(n))

def hash_route(k, n):
    return int(hashlib.md5(k.encode()).hexdigest(), 16) % n

def range_route(k, n):
    return (ord(k[0]) - ord("A")) * n // 26

def load(route, n):
    c = [0] * n
    for k in keys:
        c[route(k, n)] += 1
    return c

def moved(route, a, b):
    return sum(route(k, a) != route(k, b) for k in keys)

h, r = load(hash_route, 4), load(range_route, 4)
print("keys", len(keys))
print("hash ", h, "max", max(h), "move4->5", moved(hash_route, 4, 5))
print("range", r, "max", max(r), "move4->5", moved(range_route, 4, 5))
# keys 120
# hash  [36, 27, 36, 21] max 36 move4->5 101
# range [28, 24, 44, 24] max 44 move4->5 64
```

The 120 keys (4 per initial A-Z, extra on S as stand-in power users) are
the toy's, not a source. Range-by-initial put 44 keys on one shard; hash
spread the same set, hottest shard 36. Growing 4 shards to 5 remapped 101
keys under hash % N and 64 under the range remap.

Sources: [donnemartin/system-design-primer](https://github.com/donnemartin/system-design-primer)
(Sharding: subset per database; add shards as users grow; less traffic /
replication / more cache hits; smaller indexes generally faster; other
shards can stay up if one fails, with replication to avoid data loss;
parallel writes; last-name initial or geography; app logic and complex
SQL; lopsided load from power users; rebalance complexity, consistent
hashing can move less data; cross-shard joins; more hardware; listed with
replication, federation, denormalization, SQL tuning);
[systemdesign42/system-design-academy](https://github.com/systemdesign42/system-design-academy)
(index lists a Quora MySQL sharding case).
