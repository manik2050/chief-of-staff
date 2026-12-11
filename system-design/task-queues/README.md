# Task queues

Learning evidence for Day 52 system design. Not part of the Chief of Staff
install. The installer does not copy this folder.

Task queues receive tasks and their related data, run them, then deliver
their results. They can support scheduling and can be used to run
computationally-intensive jobs in the background. Celery has support for
scheduling and primarily has python support.

If queues start to grow significantly, the queue size can become larger
than memory, resulting in cache misses, disk reads, and even slower
performance. Back pressure can help by limiting the queue size, thereby
maintaining a high throughput rate and good response times for jobs
already in the queue. Once the queue fills up, clients get a server busy
or HTTP 503 status code to try again later, perhaps with exponential
backoff. Inexpensive calculations and realtime workflows might be better
suited for synchronous operations, as introducing queues can add delays
and complexity.

```
  producer
     |  put task + data
     v
+------------------+  full: server busy / HTTP 503
|  bounded queue   | ------> client retries later
|  (toy maxsize)   |         (perhaps exponential backoff)
+------------------+
     |  take
     v
  worker ---- result ---->
```

```python
# Toy stand-in, not Celery or RabbitMQ. python3 - <<'PY' ... PY
import queue
import threading

bound = 2  # toy maxsize, not from the primer
q = queue.Queue(maxsize=bound)
out = []
jobs = ["resize", "thumb", "export"]  # toy task names

def worker():
    while True:
        job = q.get()
        if job is None:  # toy stop signal
            q.task_done()
            return
        out.append(job + ":ok")  # toy result label
        q.task_done()

rejected = None
for job in jobs:
    try:
        q.put_nowait(job)
        print("enq", job)
    except queue.Full:
        print("503", job)
        rejected = job

t = threading.Thread(target=worker)  # one worker thread
t.start()
q.join()
q.put(rejected)  # retry after drain; no sleep (backoff not simulated)
print("retry", rejected)
q.put(None)
t.join()
print("ok", out)
# enq resize
# enq thumb
# 503 export
# retry export
# ok ['resize:ok', 'thumb:ok', 'export:ok']
```

A bound can keep work already queued from waiting behind an unbounded
backlog; a full queue surfaces as server busy or HTTP 503, and the client
retries later, perhaps with exponential backoff. Queues can add delays and
complexity, so inexpensive calculations and realtime workflows might stay
synchronous. Use a task queue when the job is computationally intensive
and belongs in the background, or when scheduling is needed (Celery,
primarily python). maxsize 2 and the three task names are the toy's, not
the primer's.

Sources: [donnemartin/system-design-primer](https://github.com/donnemartin/system-design-primer)
(Task queues; Back pressure; Disadvantage(s): asynchronism; credit Donne
Martin). Primer further reading: [What is the difference between a message
queue and a task queue?](https://www.quora.com/What-is-the-difference-between-a-message-queue-and-a-task-queue-Why-would-a-task-queue-require-a-message-broker-like-RabbitMQ-Redis-Celery-or-IronMQ-to-function).
