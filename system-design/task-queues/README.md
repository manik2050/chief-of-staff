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
or HTTP 503 status code to try again later. Clients can retry the request
at a later time, perhaps with exponential backoff.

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
# Toy stand-in, not Celery. python3 - <<'PY' ... PY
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
for job in jobs:  # burst arrives before the worker starts, so the queue fills
    try:
        q.put_nowait(job)
        print("enq", job)
    except queue.Full:
        print("503", job)  # stands in for server busy / HTTP 503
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

Use cases (e.g. inexpensive calculations and realtime workflows) might be
better suited for synchronous operations, as introducing queues can add
delays and complexity.

Sources: [donnemartin/system-design-primer](https://github.com/donnemartin/system-design-primer)
(Task queues; Back pressure; Disadvantage(s): asynchronism). Credit Donne Martin.
