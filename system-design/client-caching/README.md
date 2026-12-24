# Client caching

Learning evidence for Day 61 system design. Not part of the Chief of Staff
install. The installer does not copy this folder.

Caches can be located on the client side (OS or browser), server side,
or in a distinct cache layer.

Caching improves page load times and can reduce the load on your servers
and databases. In this model, the dispatcher will first lookup if the
request has been made before and try to find the previous result to
return, in order to save the actual execution.

```
  client <-- return result --- dispatcher
                                   |
                                   | lookup
                                   v
                                 cache

  otherwise: actual execution, store result to cache

  caches can be located on:
    client side (OS or browser) | server side | distinct cache layer
```

```python
# Toy dispatcher cache lookup. python3 - <<'PY' ... PY
cache = {}  # one cache, as in the primer's dispatcher model
executed = []  # requests that needed the actual execution

def dispatch(req):
    if req in cache:  # lookup if the request has been made before
        print("hit", req, cache[req])
        return cache[req]  # previous result, save the actual execution
    result = req.upper()  # toy stand-in for the actual execution
    executed.append(req)
    cache[req] = result  # store result to cache
    print("miss", req, result)
    return result

for req in ("a", "b", "a", "c", "b"):
    dispatch(req)
print("executed", " ".join(executed))
# miss a A
# miss b B
# hit a A
# miss c C
# hit b B
# executed a b c
```

Databases often benefit from a uniform distribution of reads and writes
across its partitions. Popular items can skew the distribution, causing
bottlenecks. Putting a cache in front of a database can help absorb
uneven loads and spikes in traffic. See [Caching](../caching/README.md),
[Reverse proxy](../reverse-proxy/README.md), and
[CDN](../cdn/README.md).

Sources: [donnemartin/system-design-primer](https://github.com/donnemartin/system-design-primer)
(Cache; Cache: Client caching).
