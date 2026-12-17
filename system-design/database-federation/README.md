# Database federation

Learning evidence for Day 56 system design. Not part of the Chief of Staff
install. The installer does not copy this folder.

There are many techniques to scale a relational database: master-slave
replication, master-master replication, federation, sharding,
denormalization, and SQL tuning. Federation (or functional partitioning)
splits up databases by function. For example, instead of a single,
monolithic database, you could have three databases: forums, users, and
products, resulting in less read and write traffic to each database and
therefore less replication lag. Smaller databases result in more data that
can fit in memory, which in turn results in more cache hits due to
improved cache locality. With no single central master serializing writes
you can write in parallel, increasing throughput.

```
  monolithic                         federated by function
  client                             client
    |                                  |
    v                                  v
  one database                       app picks the DB
  forums + users + products            |         |         |
                                       v         v         v
                                    users     forums    products
```

```python
# Toy federation, not a database. python3 - <<'PY' ... PY
dbs = {"users": {}, "forums": {}, "products": {}}

def write(fn, key, val):  # app picks the database by function
    dbs[fn][key] = val

def read(fn, key):
    return dbs[fn].get(key, "-")

write("users", "u1", "ada")
write("forums", "f1", "u1")
write("products", "p1", "widget")
print("users", read("users", "u1"), "forums", read("forums", "f1"),
      "products", read("products", "p1"))
print("join forum owner:", read("users", read("forums", "f1")))
print("no user on products:", read("products", "u1"))
# users ada forums u1 products widget
# join forum owner: ada
# no user on products: -
```

Federation is not effective if your schema requires huge functions or
tables. You'll need to update your application logic to determine which
database to read and write. Joining data from two databases is more
complex with a server link. Federation adds more hardware and additional
complexity. See [Database scaling](../database/README.md) and
[Database sharding](../database-sharding/README.md).

Sources: [donnemartin/system-design-primer](https://github.com/donnemartin/system-design-primer)
(Database: Federation, Disadvantage(s): federation; Relational database
management system: techniques to scale a relational database).
Credit: Donne Martin, system-design-primer (Database: Federation,
Disadvantage(s): federation).
Guesses: Toy values are the toy's, not the primer's: keys `u1`/`f1`/`p1`,
values `ada`/`u1`/`widget`, `-` for a miss. The toy routes reads and writes
by function to separate dicts and shows a cross-DB join as two dict lookups;
it does not model a server link, replication lag, cache, parallel writes,
threads, clocks or networks. Overlap: the main `database` note (Day 4)
already says federation is users vs products; this note uses the Federation
section (forums, users, products), the advantages, and the disadvantages.
