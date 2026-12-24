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
  dispatcher
      |
      v
  lookup
      |
      v
  client side (OS or browser)
      |
      v
  server side
      |
      v
  distinct cache layer
```

```python
# Toy client-side, server-side, distinct cache layer. python3 - <<'PY' ... PY
client = {"a": "A"}  # OS or browser
server = {"b": "B"}  # server side
layer = {"c": "C"}  # distinct cache layer

def lookup(k):
    if k in client:
        print("hit", "client side", k, client[k])
        return client[k]
    print("miss", "client side", k)
    if k in server:
        print("hit", "server side", k, server[k])
        return server[k]
    print("miss", "server side", k)
    if k in layer:
        print("hit", "distinct cache layer", k, layer[k])
        return layer[k]
    print("miss", "distinct cache layer", k)

lookup("a")
lookup("b")
lookup("c")
lookup("d")
# hit client side a A
# miss client side b
# hit server side b B
# miss client side c
# miss server side c
# hit distinct cache layer c C
# miss client side d
# miss server side d
# miss distinct cache layer d
```

Databases often benefit from a uniform distribution of reads and writes
across its partitions. Popular items can skew the distribution, causing
bottlenecks. Putting a cache in front of a database can help absorb
uneven loads and spikes in traffic. See [Caching](../caching/README.md),
[Reverse proxy](../reverse-proxy/README.md), and
[CDN](../cdn/README.md).

Sources: [donnemartin/system-design-primer](https://github.com/donnemartin/system-design-primer)
(Cache; Cache: Client caching).
