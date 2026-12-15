# Back pressure

Learning evidence for Day 54 system design. Not part of the Chief of Staff
install. The installer does not copy this folder.

A producer that outruns its consumer fills a queue. If that queue has no
bound, the primer's Asynchronism section says the size can pass memory:
cache misses, disk reads, and slower work for jobs already queued. Back
pressure is the fix: limit the queue size so already-accepted work keeps a
high throughput and a good response time. Once the queue is full, the
primer has the client see server-busy or HTTP 503 and retry later, perhaps
with exponential backoff.

The academy's tradeoff 48 is the same choice. Deep queues store more work
when the producer is faster than the consumer, which absorbs a short spike.
If the queue gets too large, requests sit and go stale. Backpressure slows
or rejects the producer so the backlog cannot grow without a limit. Use a
deep queue for a burst you can drain; use backpressure when the arrival
rate stays above what the consumer can do. RSocket's wording: slowing data
flow so the receiver is not overwhelmed. Without it, pending requests can
take the system down.

Four ways to spend the bound, from the sources (not a new taxonomy):

- Block. Bound the input queue and let a full put wait. Thompson (the
  primer's further reading) has that wait block the thread that is reading
  the network; TCP then fills send buffers and the pressure travels
  upstream.
- Shed. Same bound, no wait: HTTP 503 now. Load shedding, in academy
  tradeoff 47, rejects work so the rest can still complete. Shopify pairs
  rate limiting, load shedding, and a back-pressure pattern so extra
  requests do not break the service.
- Drop. When you cannot reject (a firehose), Thompson says drop and take
  the latest view rather than act on stale data. RSocket: buffer analytics;
  drop on a channel that needs strong consistency.
- Signal. Tell the producer the remaining capacity instead of waiting for a
  full buffer. RSocket leasing: the receiver says how many messages it will
  take. Meta's XFaaS throttles on a backpressure signal from the backend
  (error, latency, capacity), then raises the rate slowly, like TCP.

```
  producer
     |
     | put  (ok while qsize < bound)
     v
+------------------+  full: block / 503 / drop / wait-for-lease
| bounded queue    |
| primer: limit it |
+------------------+
     |
     | take
     v
  consumer  (own pace)
```

```python
# Toy bound, not a broker. python3 - <<'PY' ... PY
from collections import deque
from queue import Queue, Full

CAP = 2  # toy bound; primer: limit the queue size

def reject_run(items):
    q = Queue(maxsize=CAP)
    out = []
    for x in items:
        try:
            q.put_nowait(x)
            out.append("ok")
        except Full:
            out.append("503")  # primer: server busy / HTTP 503
    kept = []
    while not q.empty():
        kept.append(q.get_nowait())
    return out, kept

def drop_oldest_run(items):
    buf = deque(maxlen=CAP)  # overflow drops the oldest
    out = []
    for x in items:
        dropped = buf[0] if len(buf) == CAP else None
        buf.append(x)
        out.append("drop" if dropped is not None else "ok")
    return out, list(buf)

def block_run(items):
    q = Queue(maxsize=CAP)
    out = []
    for x in items:
        if q.full():
            out.append("block")  # would wait; do not hang the toy
        else:
            q.put_nowait(x)
            out.append("ok")
    return out

def signal_run(items, lease):
    # RSocket leasing: receiver says how many it will take
    out, left = [], lease
    for x in items:
        if left == 0:
            out.append("wait")
        else:
            left -= 1
            out.append("ok")
    return out

items = [0, 1, 2, 3]
rej, kept_r = reject_run(items)
drp, kept_d = drop_oldest_run(items)
print("reject", " ".join(rej), "kept", kept_r)
print("drop  ", " ".join(drp), "kept", kept_d)
print("block ", " ".join(block_run(items)))
print("signal", " ".join(signal_run(items, lease=CAP)))

q = Queue(maxsize=CAP)
q.put_nowait(0)
q.put_nowait(1)
took = q.get_nowait()
try:
    q.put_nowait(9)
    after = "ok"
except Full:
    after = "503"
print("after take", took, after)
# reject ok ok 503 503 kept [0, 1]
# drop   ok ok drop drop kept [2, 3]
# block  ok ok block block
# signal ok ok wait wait
# after take 0 ok
```

A bounded `Queue` keeps the first two items and returns 503 for the rest;
`deque(maxlen=2)` keeps the last two. Block and signal print the same
pattern as reject in this toy because there is no consumer thread and no
lease refresh: the labels are the strategy at the bound, not extra
algorithms. One take frees a slot, so the next put is `ok` — occupancy,
not a lifetime cap. `CAP = 2` and the four-item burst are the toy's, not
the sources'.

Retries after 503 without a limit are academy tradeoff 43: they recover a
blip and they amplify an overload. The primer already pairs 503 with
exponential backoff. Pull-based consumers (tradeoff 37) are a form of
signal: the worker asks when it is ready. Skip backpressure only for a
burst you can drain; skip a deep queue when the producer will not slow
down.

Sources: [donnemartin/system-design-primer](https://github.com/donnemartin/system-design-primer)
(Asynchronism: Back pressure — limit the queue size; cache misses and
disk reads if it grows past memory; server busy or HTTP 503; retry with
exponential backoff);
[Applying back pressure when overloaded](http://mechanical-sympathy.blogspot.com/2012/05/apply-back-pressure-when-overloaded.html)
(Martin Thompson; primer further reading — bound the queue, block the
receiving thread, TCP buffers upstream; drop a firehose for a fresh view);
[systemdesign42/system-design-academy](https://github.com/systemdesign42/system-design-academy)
([50 System Design Tradeoffs](https://newsletter.systemdesign.one/p/system-design-tradeoffs)
— 47 load shedding vs graceful degradation; 48 deep queues vs backpressure;
43 retries vs load amplification; 37 push vs pull);
[How Canva Supports Real-Time Collaboration for 135 Million Monthly Users](https://newsletter.systemdesign.one/p/rsocket)
(RSocket: backpressure is slowing data flow; buffer analytics, drop for
strong consistency; leasing);
[How Shopify Handles Flash Sales at 32 Million Requests per Minute](https://newsletter.systemdesign.one/p/shopify-flash-sale)
(rate limiting, load shedding, back-pressure pattern);
[How Meta Serverless Handles 11.5 Million Function Calls per Second](https://newsletter.systemdesign.one/p/serverless-architecture)
(backpressure-based throttling; signal from error, latency, capacity).
