# NoSQL

Learning evidence for Day 51 system design. Not part of the Chief of Staff
install. The installer does not copy this folder.

NoSQL is a collection of items in a key-value store, document store, wide
column store, or graph database (primer, Donne Martin). Data is
denormalized; joins generally run in application code. Most NoSQL stores
lack true ACID transactions and favor eventual consistency. BASE is the
usual label: basically available (the system guarantees availability),
soft state (state may change over time even without input), eventual
consistency (it becomes consistent over a period with no further input).
Versus CAP, BASE chooses availability over consistency.

```
  SQL / ACID                         NoSQL / BASE
  tables, strict schema              denormalized items
  joins in the engine                joins in the app
  transaction: all or nothing        replica may lag; then catch up

  key-value     k -> v               O(1); cache, cart (dict stand-in)
  document      k -> {fields...}     fields may differ; query inside
  wide column   rowkey -> cols@ts    range scan; large sets
  graph         node --arc--> node   many-to-many; social
```

Key-value (hash table): O(1) reads and writes, often memory or SSD;
simple models or rapidly-changing data such as an in-memory cache.
Limited operations shift complexity to the app. Academy: the key is the
only way in; sessions, carts, flags, counters.

Document (KV with documents as values): XML, JSON, binary; one document
holds an object; query the internal structure. Documents in a group may
have completely different fields. High flexibility; occasionally changing
data. Academy: catalogs, profiles, content; copies of a fact can drift;
relationships fall to application code.

Wide column (nested map of row key to columns with timestamps): access a
column by row key; high availability and high scalability; very large
data sets. Primer names Bigtable, HBase, Cassandra. Academy: message
history, activity feeds, device telemetry.

Graph: node is a record, arc is a relationship; many foreign keys or
many-to-many; social network. Relatively new, not yet widely used.
Academy: fraud rings, recommendations, social graphs; spreading a graph
across machines is hard because edges cross partitions.

```python
# Toy dicts, not Redis/Mongo. python3 - <<'PY' ... PY
kv = {"cart:1": "sku=A,n=2"}          # stand-in key-value store
docs = {"p1": {"size": 9}, "p2": {"res": "4k"}}  # different fields
users, orders = {"u1": "Ann"}, [("o1", "u1")]
print("kv", kv["cart:1"])
print("docs", sorted(docs["p1"]), sorted(docs["p2"]))
print("join", [(o, users[u]) for o, u in orders])  # join in the app
a, b = 10, 0
print("acid abort", a, b)              # transfer never started
a, b = 0, 10
print("acid commit", a, b)             # all or nothing
rep = {"A": "v2", "B": "v1"}
print("base lag", rep["A"], rep["B"])  # soft: disagree without input
rep["B"] = rep["A"]
print("base catch", rep["A"], rep["B"])
# kv sku=A,n=2
# docs ['size'] ['res']
# join [('o1', 'Ann')]
# acid abort 10 0
# acid commit 0 10
# base lag v2 v1
# base catch v2 v2
```

Reasons for SQL (primer): structured data, strict schema, relational
data, complex joins, transactions, clear scaling patterns, established
tooling, fast index lookups. Reasons for NoSQL: semi-structured data,
dynamic schema, non-relational data, no need for complex joins, many TB
or PB, very data-intensive work, very high IOPS. Sample NoSQL fits:
clickstream and logs, leaderboards, shopping carts, hot tables,
metadata. Academy #19: use relational when flexible queries and
relationships matter; use NoSQL when horizontal scaling around known
access patterns matters (new query patterns get harder). ACID on SQL
(primer): atomicity, consistency, isolation, durability. The toy's
cart string, names, and replica labels are stand-ins, not source data.

Sources: [donnemartin/system-design-primer](https://github.com/donnemartin/system-design-primer)
(NoSQL: four stores; denormalized, joins in app; lack true ACID, eventual
consistency; BASE vs CAP; KV O(1)/cache; document flexibility; wide column
Bigtable/HBase/Cassandra, large sets; graph M2M/social, not widely used;
SQL or NoSQL reasons and sample workloads; RDBMS ACID). Credit Donne
Martin. [systemdesign42/system-design-academy](https://github.com/systemdesign42/system-design-academy)
([Types of databases](https://newsletter.systemdesign.one/p/types-of-databases-and-when-to-use-them)
(document/KV/wide-column/graph tradeoffs and when),
[50 System Design Tradeoffs](https://newsletter.systemdesign.one/p/system-design-tradeoffs)
(#19 relational vs NoSQL)).
