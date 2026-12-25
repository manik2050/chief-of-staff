# Web server caching

Learning evidence for Day 62 system design. Not part of the Chief of Staff
install. The installer does not copy this folder.

Reverse proxies and caches such as Varnish can serve static and dynamic
content directly. Web servers can also cache requests, returning
responses without having to contact application servers.

Caching improves page load times and can reduce the load on your servers
and databases. In this model, the dispatcher will first lookup if the
request has been made before and try to find the previous result to
return, in order to save the actual execution.

```
  request
    |
    v
  web server / reverse proxy / Varnish cache
    |
    | cached request --> serve static and dynamic content
    |                    directly --> response
    |                    (no application servers)
    |
  otherwise
    |
    v
  application servers -- store --> cache --> response
```

```python
# Toy web-server cache, not Varnish. python3 - <<'PY' ... PY
cache = {}  # web server cache of requests -> responses
contacted = []  # requests that contacted application servers
application_servers = {"static": "css", "dynamic": "page"}

def handle(req):
    if req in cache:  # return without contacting application servers
        print("hit", req, cache[req])
        return cache[req]
    resp = application_servers[req]  # contact application servers
    contacted.append(req)
    cache[req] = resp  # store the response
    print("miss", req, resp)
    return resp

for req in ("static", "dynamic", "static", "dynamic"):
    handle(req)
print("contacted", " ".join(contacted))
# miss static css
# miss dynamic page
# hit static css
# hit dynamic page
# contacted static dynamic
```

Databases often benefit from a uniform distribution of reads and writes
across its partitions. Popular items can skew the distribution, causing
bottlenecks. Putting a cache in front of a database can help absorb
uneven loads and spikes in traffic. See [Caching](../caching/README.md),
[Reverse proxy](../reverse-proxy/README.md), and
[CDN](../cdn/README.md).

Sources: [donnemartin/system-design-primer](https://github.com/donnemartin/system-design-primer)
(Cache; Cache: Web server caching).
