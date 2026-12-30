# HTTP

Learning evidence for Day 65 system design. Not part of the Chief of Staff
install. The installer does not copy this folder.

HTTP is a method for encoding and transporting data between a client and a
server. It is a request/response protocol: clients issue requests and
servers issue responses with relevant content and completion status info
about the request. HTTP is self-contained, allowing requests and responses
to flow through many intermediate routers and servers that perform load
balancing, caching, encryption, and compression.

A basic HTTP request consists of a verb (method) and a resource (endpoint).
HTTP is an application layer protocol relying on lower-level protocols such
as TCP and UDP. Below are common HTTP verbs:

```
client -- verb + resource --> intermediate routers and servers
           load balancing, caching, encryption, compression
client <- content + completion status --

Verb | Description | Idempotent* | Safe | Cacheable
GET | Reads a resource | Yes | Yes | Yes
POST | Creates a resource or trigger a process that handles data | No | No | Yes if response contains freshness info
PUT | Creates or replace a resource | Yes | No | No
PATCH | Partially updates a resource | No | No | Yes if response contains freshness info
DELETE | Deletes a resource | Yes | No | No

*Can be called many times without different outcomes.
```

```python
# Toy HTTP request/response, not a server. python3 - <<'PY' ... PY
# dict as stand-in. no threads, no clock, no randomness, no network.

data = {}

def request(verb, resource, body=""):
    # self-contained: verb (method) and a resource (endpoint)
    if verb == "GET":
        out = data.get(resource, "none")  # Reads a resource
    elif verb == "POST":
        # Creates a resource or trigger a process that handles data
        data[resource] = (data.get(resource, "") + " " + body).strip()
        out = data[resource]
    elif verb == "PUT":
        data[resource] = body  # Creates or replace a resource
        out = data[resource]
    elif verb == "PATCH":
        # Partially updates a resource. concat is a toy stand-in.
        data[resource] = data.get(resource, "") + body
        out = data[resource]
    elif verb == "DELETE":
        data.pop(resource, None)  # Deletes a resource
        out = "none"
    print(verb, resource, out)

request("PUT", "doc", "v1")
request("PUT", "doc", "v1")
request("GET", "doc")
request("POST", "bag", "a")
request("POST", "bag", "b")
request("PATCH", "doc", "!")
request("PATCH", "doc", "!")
request("DELETE", "doc")
request("DELETE", "doc")
# PUT doc v1
# PUT doc v1
# GET doc v1
# POST bag a
# POST bag a b
# PATCH doc v1!
# PATCH doc v1!!
# DELETE doc none
# DELETE doc none
```

HTTP is an application layer protocol relying on lower-level protocols such
as TCP and UDP. See [Communication](../communication/README.md) and
[What happens when you type a URL into your browser](../type-url-into-browser/README.md).

Sources: [donnemartin/system-design-primer](https://github.com/donnemartin/system-design-primer)
(Communication: Hypertext transfer protocol (HTTP)).
