# Back pressure

Learning evidence for Day 54 system design. Not part of the Chief of Staff
install. The installer does not copy this folder.

Message queues receive, hold, and deliver messages. If an operation is too slow to perform inline, an
application publishes a job to the queue, then notifies the user of job
status. A worker picks up the job from the queue, processes it, then
signals the job is complete. The user is not blocked and the job is
processed in the background.

If queues start to grow significantly, the queue size can become larger
than memory, resulting in cache misses, disk reads, and even slower
performance. Back pressure can help by limiting the queue size, thereby
maintaining a high throughput rate and good response times for jobs
already in the queue. Once the queue fills up, clients get a server busy
or HTTP 503 status code to try again later. Clients can retry the request
at a later time, perhaps with exponential backoff.

```
  producer
     |  publish job
     v
+---------------------+  full: server busy / HTTP 503
| bounded queue       | ------> client retries later
| (limit: queue size) |         (perhaps exponential backoff)
+---------------------+
     |  pick up job
     v
  worker ---- signals job complete ---->
```

```python
# Toy queue, not a broker. python3 - <<'PY' ... PY
from queue import Queue, Full

q = Queue(maxsize=3)  # toy limit on the queue size
rejected = []

def publish(job):  # client side: publish, or get 503 when the queue is full
    try:
        q.put_nowait(job)
        print("publish", job, "ok")
    except Full:
        print("publish", job, "503")
        rejected.append(job)

def work_one():  # worker side: pick up one job, process it, signal complete
    if not q.empty():
        print("complete", q.get_nowait())

for job in ["j1", "j2", "j3", "j4"]:
    publish(job)
work_one()
for job in rejected:  # retry later
    publish(job)
while not q.empty():
    work_one()
# publish j1 ok
# publish j2 ok
# publish j3 ok
# publish j4 503
# complete j1
# publish j4 ok
# complete j2
# complete j3
# complete j4
```

The user is not blocked while the job is processed in the background.
During this time, the client might optionally do a small amount of
processing to make it seem like the task has completed. For example, if
posting a tweet, the tweet could be instantly posted to your timeline, but
it could take some time before your tweet is actually delivered to all of
your followers. See [Message queues](../message-queues/README.md).

Sources: [donnemartin/system-design-primer](https://github.com/donnemartin/system-design-primer)
(Asynchronism: Message queues; Back pressure).
