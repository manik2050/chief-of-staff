# SQL tuning

Learning evidence for Day 50 system design. Not part of the Chief of Staff
install. The installer does not copy this folder.

SQL tuning is a broad topic and many books have been written as reference.
It's important to benchmark and profile to simulate and uncover bottlenecks.
Benchmark: simulate high-load situations with tools such as ab. Profile:
enable tools such as the slow query log to help track performance issues.

Benchmarking and profiling might point you to the following optimizations.
Tighten up the schema: MySQL dumps to disk in contiguous blocks for fast
access. Use CHAR instead of VARCHAR for fixed-length fields; CHAR
effectively allows for fast, random access, whereas with VARCHAR, you must
find the end of a string before moving onto the next one. Use TEXT for
large blocks of text such as blog posts; TEXT also allows for boolean
searches, and using a TEXT field results in storing a pointer on disk that
is used to locate the text block. Use INT for larger numbers up to 2^32 or
4 billion. Use DECIMAL for currency to avoid floating point representation
errors. Avoid storing large BLOBS, store the location of where to get the
object instead. VARCHAR(255) is the largest number of characters that can
be counted in an 8 bit number, often maximizing the use of a byte in some
RDBMS. Set the NOT NULL constraint where applicable to improve search
performance. Use good indices: columns that you are querying (SELECT,
GROUP BY, ORDER BY, JOIN) could be faster with indices, usually a
self-balancing B-tree that keeps data sorted and allows searches,
sequential access, insertions, and deletions in logarithmic time. Avoid
expensive joins: denormalize where performance demands it. Partition
tables: break up a table by putting hot spots in a separate table to help
keep it in memory. Tune the query cache.

```
  benchmark (ab) / profile (slow query log)
              |
              v
  might point at CHAR vs VARCHAR     or     scan vs index
  random access vs walk to each end         B-tree on queried columns
```

```python
# Toy counters, not a database. python3 - <<'PY' ... PY
rows = ["Ada", "Bob", "Cam", "Dot", "Eve", "Fay", "Gus", "Hal"]
index = {n: i for i, n in enumerate(rows)}  # a dict stands in for an index

def char_jumps(i):
    return 1  # CHAR: random access to slot i, counted as 1 toy jump

def varchar_walk(i):
    # toy steps: each string's characters plus 1 to find its end
    return sum(len(rows[j]) + 1 for j in range(i + 1))

def scan(name):
    visits = 0
    for n in rows:
        visits += 1
        if n == name:
            return visits
    return visits

def indexed(name):
    _ = index[name]
    return 1  # 1 dict probe, not a B-tree walk

def insert(name):
    rows.append(name)
    index[name] = len(rows) - 1
    return 2  # row plus index update

last = len(rows) - 1
print("rows", len(rows))
print("char_jumps", char_jumps(last), "varchar_walk", varchar_walk(last))
print("scan_Hal", scan("Hal"), "index_Hal", indexed("Hal"))
print("insert_writes", insert("Ivy"))
# rows 8
# char_jumps 1 varchar_walk 32
# scan_Hal 8 index_Hal 1
# insert_writes 2
```

The 8 rows, CHAR 1 jump, VARCHAR walk 32 toy steps (characters plus one
end-of-string step each), scan 8, index 1 (a dict probe; the source says
indices are usually a B-tree with searches in logarithmic time), and insert
2 writes are the toy's, not a source. Placing an index can keep the data in
memory, requiring more space; writes could also be slower since the index
also needs to be updated. When loading large amounts of data, it might be
faster to disable indices, load the data, then rebuild the indices. In
some cases, the query cache could lead to performance issues.

Sources: [donnemartin/system-design-primer](https://github.com/donnemartin/system-design-primer)
(SQL tuning: broad topic, many books as reference; benchmark and profile
to simulate and uncover bottlenecks; ab for high-load; slow query log;
might point to tighten the schema: contiguous dumps, CHAR vs VARCHAR,
TEXT pointer and boolean search, INT to 2^32 / 4 billion, DECIMAL for
currency, avoid large BLOBS, VARCHAR(255) and an 8 bit count, NOT NULL;
good indices on SELECT / GROUP BY / ORDER BY / JOIN, B-tree, logarithmic
time; denormalize where performance demands it; partition hot spots;
tune the query cache. Tradeoffs: index can require more space; writes
could be slower; disable then rebuild indices on large loads; query cache
could lead to performance issues.)
