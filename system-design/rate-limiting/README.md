# Rate limiting

Learning evidence for Day 53 system design. Not part of the Chief of Staff
install. The installer does not copy this folder.

Rate limiting means controlling the number of requests a user can make
within a time window. For example, an app allows only 5 login attempts
an hour; later attempts are blocked until the time window passes. The
limiter tracks requests by IP address, user ID, or API key and rejects the
extra ones (response status code: 429 Too Many Requests). This prevents
abuse and server overload. A limiter is a good choice if a change in the
pace of requests does not affect the user experience. Rejecting
low-priority requests under heavy load is called load shedding.

Token bucket is one of the most popular strategies, and the one Stripe
uses: each user gets a bucket of tokens, new tokens are added at a fixed
rate, each request needs 1 token, and an empty bucket blocks. With 5
tokens and 1 token refilled per hour, a user can make 5 requests in a few
seconds, then wait 1 hour for an extra one. Leaky bucket smooths traffic,
but unused capacity is lost and it blocks requests during a traffic burst.
Fixed window resets the counter to 0 when a new block starts; a user could
double their allowed requests by sending them at the end of one window and
the start of the next. Sliding window counter approximates the requests in
the last hour, and the count is approximate. Sliding window log keeps
request timestamps, so it is precise and fair, yet memory and CPU-intensive.

```
client (IP address, user ID, or API key)
   |
   v
+--------------------------------+
| rate limiter                   |  over the limit:
|   token bucket (Stripe)        |  429 Too Many Requests
|   Redis: in-memory, low latency|  (Stripe: 429 or 503)
+--------------------------------+
   |  under the limit
   v
  API

fixed window:  counter resets to 0 at each block edge
sliding log:   timestamps inside a rolling window
```

```python
# Toy limiter, not Redis. python3 - <<'PY' ... PY
H, N = 3600, 5  # 5 per hour, 1 token per hour; times are toy seconds

def token_bucket(times):  # starts with 5 tokens, refills 1 per hour (worked out on each call)
    tokens, last, out = float(N), 0, []
    for t in times:
        tokens, last = min(N, tokens + (t - last) / H), t
        ok = tokens >= 1
        if ok:
            tokens -= 1
        out.append(ok)
    return out

def fixed_window(times):  # equal hour blocks, count resets to 0 in a new block
    count, block, out = 0, None, []
    for t in times:
        if t // H != block:
            block, count = t // H, 0
        ok = count < N
        if ok:
            count += 1
        out.append(ok)
    return out

def sliding_log(times):  # keeps timestamps from the last hour only
    log, out = [], []
    for t in times:
        log = [s for s in log if s > t - H]
        ok = len(log) < N
        if ok:
            log.append(t)
        out.append(ok)
    return out

edge = [3599] * 5 + [3600] * 5  # end of one window, start of the next
def show(name, out):
    print(name, " ".join("ok" if ok else "429" for ok in out))

show("token bucket:", token_bucket([0] * 6 + [H]))
show("fixed window:", fixed_window(edge))
show("sliding log: ", sliding_log(edge))
# token bucket: ok ok ok ok ok 429 ok
# fixed window: ok ok ok ok ok ok ok ok ok ok
# sliding log:  ok ok ok ok ok 429 429 429 429 429
```

Users from a building might share the same IP address, so it is better to
rate limit a person using an API key instead of their IP address. A banking
app needs precision and fairness, so the sliding window log is better for
it. Stripe built its limiter on Redis and considered bypass on failure,
panic mode to switch it off, alerts, and tuning. It names four types:
request (first line of defense, the most popular), concurrent requests,
fleet usage load shedder (critical APIs reserve 20% of computing capacity),
and worker utilization load shedder (last line of defense).

Sources: [donnemartin/system-design-primer](https://github.com/donnemartin/system-design-primer)
(Additional system design interview questions: Design an API rate limiter);
[Rate Limiting Strategies Explained](https://newsletter.systemdesign.one/p/rate-limiting);
[This Is How Stripe Does Rate Limiting to Build Scalable APIs](https://newsletter.systemdesign.one/p/rate-limiter).
