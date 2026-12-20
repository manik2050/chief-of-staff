# NoSQL

Learning evidence for Day 51 system design. Not part of the Chief of Staff
install. The installer does not copy this folder.

NoSQL is a collection of data items represented in a key-value store,
document store, wide column store, or a graph database. Data is
denormalized, and joins are generally done in the application code. Most
NoSQL stores lack true ACID transactions and favor eventual consistency.

BASE is often used to describe the properties of NoSQL databases. In
comparison with the CAP theorem, BASE chooses availability over
consistency. Basically available: the system guarantees availability.
Soft state: the state of the system may change over time, even without
input. Eventual consistency: the system will become consistent over a
period of time, given that the system doesn't receive input during that
period.

```
key-value     key -> value                 abstraction: hash table
document      key -> document              key-value store with documents
                                           stored as values
wide column   row key -> columns           nested map; each value has a
                         (name, value,     timestamp
                          timestamp)
graph         node --arc--> node           node is a record, arc is a
                                           relationship between two nodes
```

```python
# Toy dicts and lists, not a database. python3 - <<'PY' ... PY
kv = {"cart": "sku=A,n=2"}            # a dict stands in for a key-value store
docs = {"p1": {"size": 9}, "p2": {"res": "4k"}}  # fields differ per document
wide = {"r1": {"name": ("Ann", 1), "city": ("NYC", 2)}}  # (value, tick)
arcs = [("Ann", "Bob"), ("Ann", "Cy")]  # (node, node) pairs stand in for arcs
users, orders = {"u1": "Ann"}, [("o1", "u1")]  # separate tables, no join engine
rep = {"A": "v2", "B": "v1"}          # two replicas; v1/v2 are toy labels
print("kv", kv["cart"])
print("docs", sorted(docs["p1"]), sorted(docs["p2"]))
print("wide", sorted(wide["r1"]), "city tick", wide["r1"]["city"][1])
print("graph", [b for a, b in arcs if a == "Ann"])
print("join", [(o, users[u]) for o, u in orders])  # join done in the app
print("lag", rep["A"], rep["B"])        # replicas A and B hold different versions
rep["B"] = rep["A"]                   # toy copies A onto B; they match
print("catch", rep["A"], rep["B"])
# kv sku=A,n=2
# docs ['size'] ['res']
# wide ['city', 'name'] city tick 2   tick is a toy counter, not a clock
# graph ['Bob', 'Cy']
# join [('o1', 'Ann')]
# lag v2 v1
# catch v2 v2
```

A key-value store generally allows for O(1) reads and writes and is
often backed by memory or SSD; since it offers only a limited set of
operations, complexity is shifted to the application layer if additional
operations are needed. A document store provides high flexibility and is
often used for working with occasionally changing data. A wide column
store offers high availability and high scalability and is often used
for very large data sets (e.g. Bigtable, HBase, Cassandra). A graph
database is optimized for complex relationships with many foreign keys
or many-to-many relationships, such as a social network; graph databases
are relatively new and not yet widely used. Reasons for SQL: structured
data, strict schema, relational data, need for complex joins,
transactions, clear patterns for scaling, more established (developers,
community, code, tools, etc), lookups by index are very fast. Reasons
for NoSQL: semi-structured data, dynamic or flexible schema,
non-relational data, no need for complex joins, many TB (or PB) of data,
very data intensive workload, very high throughput for IOPS. Sample data
well-suited for NoSQL: rapid ingest of clickstream and log data, leaderboard or scoring
data, temporary data such as a shopping cart, frequently accessed
('hot') tables, metadata/lookup tables.

Sources: [donnemartin/system-design-primer](https://github.com/donnemartin/system-design-primer)
(NoSQL; Key-value store; Document store; Wide column store; Graph
database; SQL or NoSQL; Relational database management system (RDBMS)).
