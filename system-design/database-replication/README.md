# Database replication

Learning evidence for Day 55 system design. Not part of the Chief of Staff
install. The installer does not copy this folder.

The primer's Replication section points at two Database topologies:
master-slave (leader-follower) and master-master (leader-leader). The
master serves reads and writes, replicating writes to one or more slaves,
which serve only reads. Slaves can also replicate to additional slaves in
a tree-like fashion. If the master goes offline, the system can continue
to operate in read-only mode until a slave is promoted to a master or a
new master is provisioned.

Both masters serve reads and writes and coordinate with each other on
writes. If either master goes down, the system can continue to operate
with both reads and writes. Fail-over and replication are complementary.
A synchronous copy waits for another replica before acknowledging the
write; an asynchronous copy answers first and replicas catch up later.
The more read slaves, the more you have to replicate, which leads to
greater replication lag.

```
  leader-follower                         leader-leader
  writes on leader                        both write and coordinate
  followers replay + serve reads          either down: still read/write
  leader down: read-only until
  a follower is promoted

  async write: ack, then copy (lag ok)
  sync write:  copy, then ack (less loss on failover)
```

```python
# Toy async leader-follower, not a database. python3 - <<'PY' ... PY
leader, follower = [], []

def write_async(v):
    leader.append(v)  # ack without waiting for the follower

def write_sync(v):
    leader.append(v)
    follower.append(v)  # wait for the replica before ack

def catch_up(n):
    copied = 0
    while len(follower) < len(leader) and copied < n:
        follower.append(leader[len(follower)])
        copied += 1
    return copied

def failover():
    return list(follower)  # promote; uncopied leader writes are gone

for v in "abc":
    write_async(v)
print("async 3 writes leader", "".join(leader), "follower", "".join(follower) or "-")
print("read follower", "".join(follower) or "-", "lag", len(leader) - len(follower))
catch_up(2)
print("catch_up 2 follower", "".join(follower), "lag", len(leader) - len(follower))
print("failover lagging", "".join(failover()))
catch_up(1)
print("catch_up 1 failover", "".join(failover()))
leader.clear(); follower.clear()
write_sync("a"); write_sync("b"); write_sync("c")
print("sync 3 writes failover", "".join(failover()))
# async 3 writes leader abc follower -
# read follower - lag 3
# catch_up 2 follower ab lag 1
# failover lagging ab
# catch_up 1 failover abc
# sync 3 writes failover abc
```

The 3 writes, catch-up of 2 then 1, and lag counts are the toy's, not a
source. Async acked `abc` while the follower still had nothing; a replica
read was empty and lag was 3. Copying 2 left `ab` on the follower (lag 1);
promoting then lost `c`. After the last copy, failover kept `abc`. The
sync path copied before ack, so failover kept all three. There is a
potential for loss of data if the master fails before any newly written
data can be replicated to other nodes. Additional logic is needed to
promote a slave to a master. Most master-master systems are either loosely
consistent (violating ACID) or have increased write latency due to
synchronization; conflict resolution comes more into play as more write
nodes are added and as latency increases. Replication adds more hardware
and additional complexity.

Sources: [donnemartin/system-design-primer](https://github.com/donnemartin/system-design-primer)
(Availability patterns: Fail-over and Replication, master-slave and
master-master; Consistency patterns: async eventual vs sync strong;
Database: Master-slave replication, Master-master replication,
Disadvantage(s): replication — data loss before copy, replay load, more
slaves greater lag, sequential replica writes, more hardware);
[systemdesign42/system-design-academy](https://github.com/systemdesign42/system-design-academy)
([Consistency Patterns](https://systemdesign.one/consistency-patterns/)
(leader-follower failover is read-only; multi-leader stays read/write;
sync vs async copy),
[50 System Design Tradeoffs](https://newsletter.systemdesign.one/p/system-design-tradeoffs)
(#12 sync vs async replication; #14 replica reads vs primary reads)).
