# Database sharding

Learning evidence for Day 48 system design. Not part of the Chief of Staff
install. The installer does not copy this folder.

Sharding distributes data across different databases such that each
database can only manage a subset of the data. Taking a users database as
an example, as the number of users increases, more shards are added to the
cluster. Similar to the advantages of federation, sharding results in less
read and write traffic, less replication, and more cache hits. Index size
is also reduced, which generally improves performance with faster queries.

If one shard goes down, the other shards are still operational, although
you will want to add some form of replication to avoid data loss. There is
no single central master serializing writes, allowing you to write in
parallel with increased throughput. Common ways to shard a table of users
are the user's last name initial or the user's geographic location. The
primer lists sharding among its techniques to scale a relational database,
with master-slave replication, master-master replication, federation,
denormalization, and SQL tuning.

```
  users table
    |
    v
  shard by e.g. last name initial or geographic location
  (toy also tries hash(key) % N)
    |         |         |         |
    v         v         v         v
  shard-0   shard-1   shard-2   shard-3
  each manages a subset; one down, the others still operational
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

The 120 keys (4 per initial A-Z, 20 on S as stand-in power users) are the
toy's, not a source. The range-by-initial split put 44 keys on one shard,
the lopsided load the primer says a set of power users on a shard could cause;
hash spread the same set, hottest shard 36. Growing 4 shards to 5 remapped
101 keys under hash % N and 64 under the range split. The primer says
rebalancing adds additional complexity and a sharding function based on
consistent hashing can reduce the amount of transferred data. You will need
to update application logic to work with shards, which could result in
complex SQL queries; joining data from multiple shards is more complex; and
sharding adds more hardware and additional complexity.

Sources: [donnemartin/system-design-primer](https://github.com/donnemartin/system-design-primer)
(Sharding: subset per database; users example, more shards as users grow;
less read and write traffic, less replication, more cache hits; smaller
index generally faster queries; other shards still operational, with
replication to avoid data loss; no central master, parallel writes; last
name initial or geographic location; application logic and complex SQL;
lopsided load from power users; rebalancing complexity, consistent hashing
can reduce transferred data; cross-shard joins; more hardware. Relational
database management system: techniques to scale a relational database).
