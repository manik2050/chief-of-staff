# Database replication

Learning evidence for Day 55 system design. Not part of the Chief of Staff
install. The installer does not copy this folder.

There are two complementary patterns to support high availability:
fail-over and replication. There are many techniques to scale a relational
database: master-slave replication, master-master replication, federation,
sharding, denormalization, and SQL tuning. The master serves reads and
writes, replicating writes to one or more slaves, which serve only reads.
Slaves can also replicate to additional slaves in a tree-like fashion. If
the master goes offline, the system can continue to operate in read-only
mode until a slave is promoted to a master or a new master is provisioned.

Both masters serve reads and writes and coordinate with each other on
writes. If either master goes down, the system can continue to operate
with both reads and writes. Eventual consistency: after a write, reads
will eventually see it (typically within milliseconds); data is replicated
asynchronously. Strong consistency: after a write, reads will see it; data
is replicated synchronously.

```
  master-slave                        master-master
  master: reads + writes              both masters: reads + writes
  writes replicated to slaves         coordinate with each other on writes
  slaves: reads only                  either down: both reads + writes
  slaves -> more slaves (tree-like)
  master offline: read-only until
  a slave is promoted or a new
  master is provisioned
```

```python
# Toy master-slave, not a database. python3 - <<'PY' ... PY
master, slave = [], []
tree_slave = []

def write(v):  # master serves writes
    master.append(v)

def replicate(dst, src):  # one replica copies the next write it does not have yet
    if len(dst) < len(src):
        dst.append(src[len(dst)])

def read_slave():  # slave serves only reads
    return "".join(slave) or "-"

def master_fails():  # what the slave holds if the master fails
    return "".join(slave) or "-"

for v in "abc":
    write(v)
print("master writes a b c: master", "".join(master), "slave", read_slave())
replicate(slave, master)
replicate(slave, master)
replicate(tree_slave, slave)
print("slave copied 2, tree slave copied 1: slave", read_slave(), "tree slave", "".join(tree_slave))
print("master fails now: slave has", master_fails())
replicate(slave, master)
print("slave copied 1 more, master fails: slave has", master_fails())
# master writes a b c: master abc slave -
# slave copied 2, tree slave copied 1: slave ab tree slave a
# master fails now: slave has ab
# slave copied 1 more, master fails: slave has abc
```

There is a potential for loss of data if the master fails before any newly
written data can be replicated to other nodes. Writes are replayed to the
read replicas. If there are a lot of writes, the read replicas can get
bogged down with replaying writes and can't do as many reads. The more
read slaves, the more you have to replicate, which leads to greater
replication lag. On some systems, writing to the master can spawn multiple
threads to write in parallel, whereas read replicas only support writing
sequentially with a single thread. Additional logic is needed to promote
a slave to a master. You'll need a load balancer or you'll need to make
changes to your application logic to determine where to write. Most
master-master systems are either loosely consistent (violating ACID) or
have increased write latency due to synchronization. Conflict resolution
comes more into play as more write nodes are added and as latency
increases. Replication adds more hardware and additional complexity. See
[Database scaling](../database/README.md) and
[Availability patterns](../availability-patterns/README.md).

Sources: [donnemartin/system-design-primer](https://github.com/donnemartin/system-design-primer)
(Availability patterns: Replication; Consistency patterns: Eventual
consistency, Strong consistency; Database: Master-slave replication,
Master-master replication, Disadvantage(s): replication).
