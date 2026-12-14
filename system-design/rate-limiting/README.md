# Rate limiting

Learning evidence for Day 53 system design. Not part of the Chief of Staff
install. The installer does not copy this folder.

Rate limiting means controlling the number of requests a user can make
within a time window. The academy's login example is 5 attempts an hour;
later attempts are blocked until the window passes. The limiter tracks a
caller by IP address, user ID, or API key and rejects extras with HTTP
429 Too Many Requests. That is meant to prevent abuse and server
overload. Stripe's write-up (via the academy) calls a limiter a good
choice if a change in the pace of requests does not affect the user
experience, and names load shedding as rejecting low-priority traffic
under heavy load.

Token bucket is one of the most popular strategies, and the algorithm
Stripe uses. Each user gets a bucket of tokens; new tokens are added at
a fixed rate; each request needs one token; an empty bucket blocks. The
academy's example: 5 tokens, refill 1 per hour, so a user can burst 5
requests in a few seconds and then wait an hour for one more. Leaky
bucket smooths traffic: requests are water, a hole drips at a constant
rate (server capacity), overflow is a reject; unused capacity is lost,
and bursts can be blocked. Fixed window counts inside equal blocks and
resets to 0 at the next block; it is easy, but a caller can double the
allowance by sending at the end of one window and the start of the next.
Sliding window counter approximates the last hour from the current and
previous windows; the count is approximate. Sliding window log stores
timestamps, drops those outside the rolling window, and is precise and
fair, at the cost of memory and CPU. People in a building might share an
IP, so the academy prefers an API key for accuracy and fairness, and
names sliding window log for a banking app that needs both.

```
  client (IP / user ID / API key)
     |
     v
+------------------+  empty / over -> 429 (Stripe also names 503)
|  rate limiter    |  token bucket (Stripe); Redis in-memory
|                  |  panic mode: bypass / switch off on failure
+------------------+
     |  pass
     v
   API

  token bucket: refill at a fixed rate; 1 token per request; bursts ok
  fixed window: counter resets at block edges (can double at the boundary)
  sliding log: timestamps in a rolling window (precise; more memory)
```

```python
# Toy limiter, not Redis. python3 - <<'PY' ... PY
# 5 tokens, 1/hour refill, 5 req/hour, and 429 are the academy's.
# Fake clock, lazy refill, 3599/3600 edges, and ok/429 labels are the toy's.

class Clock:
    def __init__(self):
        self.t = 0.0
    def now(self):
        return self.t
    def set(self, t):
        self.t = float(t)

clock = Clock()

class TokenBucket:
    def __init__(self, cap, per_sec):
        self.cap, self.per_sec = cap, per_sec
        self.tokens, self.last = float(cap), clock.now()
    def allow(self):
        now = clock.now()
        gained = (now - self.last) * self.per_sec  # lazy refill: toy choice
        self.tokens = min(self.cap, self.tokens + gained)
        self.last = now
        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False

class FixedWindow:
    def __init__(self, limit, window):
        self.limit, self.window = limit, window
        self.count, self.start = 0, None
    def allow(self):
        start = clock.now() // self.window * self.window  # toy block edge
        if self.start != start:
            self.start, self.count = start, 0
        if self.count >= self.limit:
            return False
        self.count += 1
        return True

class SlidingLog:
    def __init__(self, limit, window):
        self.limit, self.window, self.log = limit, window, []
    def allow(self):
        now = clock.now()
        cutoff = now - self.window
        self.log = [t for t in self.log if t > cutoff]  # toy drop rule
        if len(self.log) >= self.limit:
            return False
        self.log.append(now)
        return True

def tag(ok):
    return "ok" if ok else "429"

HOUR, cap, limit = 3600, 5, 5  # 1 hour / 5: academy examples
tb = TokenBucket(cap, 1 / HOUR)
clock.set(0)
print("tb burst", [tag(tb.allow()) for _ in range(6)])
clock.set(HOUR)
print("tb +1h", tag(tb.allow()))
fw, sl = FixedWindow(limit, HOUR), SlidingLog(limit, HOUR)
clock.set(3599)
print("fw end", [tag(fw.allow()) for _ in range(5)])
clock.set(3600)
print("fw start", [tag(fw.allow()) for _ in range(5)])
clock.set(3599)
print("sl end", [tag(sl.allow()) for _ in range(5)])
clock.set(3600)
print("sl start", tag(sl.allow()))
# tb burst ['ok', 'ok', 'ok', 'ok', 'ok', '429']
# tb +1h ok
# fw end ['ok', 'ok', 'ok', 'ok', 'ok']
# fw start ['ok', 'ok', 'ok', 'ok', 'ok']
# sl end ['ok', 'ok', 'ok', 'ok', 'ok']
# sl start 429
```

Stripe built the limiter on Redis (in-memory, low latency). The academy
does not claim to know how Stripe solved the distributed case — one user
may not hit the same server — and sketches DNS pinning to a DC, an
isolated limiter per DC, twemproxy to share state, and consistent hashing
on resize; a new TCP connection might still hit a different server in
the DC. Operational notes it attributes to Stripe: bypass on failure,
429 or 503, panic mode to switch the limiter off, alerts, and tuning.
Four types: request (n per second, first line of defense, most popular);
concurrent in-progress; fleet-usage shedder (critical APIs reserve 20%
of computing capacity); worker-utilization shedder (non-critical traffic
shed on overload, re-enabled after a delay, last line of defense). The
primer has no algorithm section; it lists "Design an API rate limiter"
and links the Stripe blog. Lazy refill, 3599s/3600s, and `t > cutoff`
are the toy's.

Sources: [systemdesign42/system-design-academy](https://github.com/systemdesign42/system-design-academy)
([Rate Limiting Strategies Explained](https://newsletter.systemdesign.one/p/rate-limiting)
— Neo Kim, #90, 19 Sep 2025: control requests in a time window; 5 logins
an hour; track IP / user ID / API key; 429; token bucket, leaky bucket,
fixed window (boundary burst), sliding window counter (approximate),
sliding window log (precise, memory/CPU); API key over shared IP;
banking app -> sliding log;
[This Is How Stripe Does Rate Limiting to Build Scalable APIs](https://newsletter.systemdesign.one/p/rate-limiter)
— Neo Kim, #9, 28 Sep 2023: token bucket; Redis; 429 or 503; panic mode
and bypass on failure; four types including 20% fleet shedder; does not
claim Stripe's distributed solution, sketches DNS / twemproxy /
consistent hashing);
[donnemartin/system-design-primer](https://github.com/donnemartin/system-design-primer)
(Additional system design interview questions: Design an API rate
limiter, linking the Stripe blog; no algorithm write-up).
