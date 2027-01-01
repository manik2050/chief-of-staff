# REST

Learning evidence for Day 67 system design. Not part of the Chief of Staff
install. The installer does not copy this folder.

REST is an architectural style enforcing a client/server model where the
client acts on a set of resources managed by the server. The server provides
a representation of resources and actions that can either manipulate or get
a new representation of resources. All communication must be stateless and
cacheable.

There are four qualities of a RESTful interface: Identify resources (URI in
HTTP) - use the same URI regardless of any operation; Change with
representations (Verbs in HTTP) - use verbs, headers, and body;
Self-descriptive error message (status response in HTTP) - Use status codes,
don't reinvent the wheel; HATEOAS (HTML interface for HTTP) - your web
service should be fully accessible in a browser.

```
client
  |
  |  acts on resources managed by the server
  v
server: representation; actions manipulate or get a new representation
  |
  |  communication must be stateless and cacheable
  v
Identify resources (URI in HTTP): same URI regardless of any operation
  |
  v
Change with representations (Verbs in HTTP): verbs, headers, and body
  |
  v
Self-descriptive error message (status response in HTTP): status codes
  |
  v
HATEOAS (HTML interface for HTTP): fully accessible in a browser

Sample REST calls:
GET /someresources/anId
PUT /someresources/anId
{"anotherdata": "another value"}
```

```python
# Toy REST GET/PUT on one URI, not a network. python3 - <<'PY' ... PY
# dict of resources as stand-in. no threads, no clock, no randomness, no network.

URI = "/someresources/anId"
store = {URI: {"data": "anId"}}

def rest(verb, uri, body=None):
    if verb == "GET":
        print(verb, uri, store[uri])  # reads a stored representation
    elif verb == "PUT":
        store[uri] = body  # replaces the representation
        print(verb, uri, store[uri])

rest("GET", URI)
rest("PUT", URI, {"anotherdata": "another value"})
rest("GET", URI)
# GET /someresources/anId {'data': 'anId'}
# PUT /someresources/anId {'anotherdata': 'another value'}
# GET /someresources/anId {'anotherdata': 'another value'}
```

REST is focused on exposing data. It minimizes the coupling between
client/server and is often used for public HTTP APIs. REST uses a more
generic and uniform method of exposing resources through URIs,
representation through headers, and actions through verbs such as GET,
POST, PUT, DELETE, and PATCH. Being stateless, REST is great for
horizontal scaling and partitioning. Disadvantages: with REST being
focused on exposing data, it might not be a good fit if resources are not
naturally organized or accessed in a simple hierarchy. Example: returning
all updated records from the past hour matching a particular set of events
is not easily expressed as a path. With REST, it is likely to be
implemented with a combination of URI path, query parameters, and possibly
the request body. REST typically relies on a few verbs (GET, POST, PUT,
DELETE, and PATCH) which sometimes doesn't fit your use case. Example:
moving expired documents to the archive folder might not cleanly fit
within these verbs. Fetching complicated resources with nested hierarchies
requires multiple round trips between the client and server to render
single views, e.g. fetching content of a blog entry and the comments on
that entry. For mobile applications operating in variable network
conditions, these multiple roundtrips are highly undesirable. Over time,
more fields might be added to an API response and older clients will
receive all new data fields, even those that they do not need, as a
result, it bloats the payload size and leads to larger latencies. See
[Communication](../communication/README.md).

Sources: [donnemartin/system-design-primer](https://github.com/donnemartin/system-design-primer)
(Communication: Representational state transfer (REST)).
