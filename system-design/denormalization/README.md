# Denormalization

Learning evidence for Day 49 system design. Not part of the Chief of Staff
install. The installer does not copy this folder.

Denormalization attempts to improve read performance at the expense of some
write performance. Redundant copies of the data are written in multiple
tables to avoid expensive joins. Some RDBMS such as PostgreSQL and Oracle
support materialized views which handle the work of storing redundant
information and keeping redundant copies consistent.

Once data becomes distributed with techniques such as federation and
sharding, managing joins across data centers further increases complexity.
Denormalization might circumvent the need for such complex joins. In most
systems, reads can heavily outnumber writes 100:1 or even 1000:1. A read
resulting in a complex database join can be very expensive, spending a
significant amount of time on disk operations.

```
  normalized                         denormalized
  users --join--> orders             orders carry copied user_name
  id, name        id, user_id        id, user_id, user_name
  read: lookup users per order       read: name already on the row
  write name: one users row          write name: users + every copy
```

```python
# Toy counters, not a database. python3 - <<'PY' ... PY
users = {1: "Ada", 2: "Bob"}
norm = [(1, 1), (2, 1), (3, 2)]  # order_id, user_id
denorm = [(1, 1, "Ada"), (2, 1, "Ada"), (3, 2, "Bob")]

def read_norm(n):
    lookups = 0
    for _ in range(n):
        for _, uid in norm:
            lookups += 1
            _ = users[uid]
    return lookups

def read_denorm(n):
    lookups = 0
    for _ in range(n):
        for _, _, name in denorm:
            _ = name
    return lookups

def rename_norm(uid, name):
    users[uid] = name
    return 1

def rename_denorm(uid, name):
    writes = 1
    users[uid] = name
    for i, (oid, u, _) in enumerate(denorm):
        if u == uid:
            denorm[i] = (oid, u, name)
            writes += 1
    return writes

print("orders", len(norm), "users", len(users), "read_passes", 2)
print("norm lookups", read_norm(2), "rename_writes", rename_norm(1, "Ada L"))
print("denorm lookups", read_denorm(2), "rename_writes", rename_denorm(1, "Ada L"))
# orders 3 users 2 read_passes 2
# norm lookups 6 rename_writes 1
# denorm lookups 0 rename_writes 3
```

The 3 orders, 2 users, and 2 read passes (6 toy reads) are the toy's, not a
source. Normalized paid 6 user lookups; denormalized paid 0. Renaming one
user cost 1 toy write on the users row versus 3 (users plus 2 copied order
rows). Data is duplicated; constraints can help redundant copies of
information stay in sync, which increases complexity of the database design;
a denormalized database under heavy write load might perform worse than its
normalized counterpart.

Sources: [donnemartin/system-design-primer](https://github.com/donnemartin/system-design-primer)
(Denormalization: attempts to improve read performance at the expense of
some write performance; redundant copies in multiple tables to avoid
expensive joins; some RDBMS such as PostgreSQL and Oracle, materialized
views; federation and sharding, joins across data centers, might circumvent
complex joins; reads can heavily outnumber writes 100:1 or even 1000:1;
complex join can be very expensive, disk operations. Disadvantages:
duplicated data; constraints to keep copies in sync add design complexity;
under heavy write load it might perform worse than normalized.
[Wikipedia: Denormalization](https://en.wikipedia.org/wiki/Denormalization)
is the primer's further reading, opened).
