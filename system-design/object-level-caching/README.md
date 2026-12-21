# Object-level caching

Learning evidence for Day 58 system design. Not part of the Chief of Staff
install. The installer does not copy this folder.

See your data as an object, similar to what you do with your application
code. Have your application assemble the dataset from the database into a
class instance or a data structure(s).

Remove the object from cache if its underlying data has changed. Allows
for asynchronous processing: workers assemble objects by consuming the
latest cached object.

```
  database
    |
    v
  application assembles object
    |
    v
  cache ---- get ----> object
    |
    +-- underlying data changes --> remove object
    |
    v
  workers consume latest cached object
    |
    v
  assemble objects
```

```python
# Toy object-level cache, not a database. python3 - <<'PY' ... PY
# db rows; the application assembles them into a session object
db = {"name": "ada", "plan": "free"}
cache = {}

def assemble():  # class instance / data structure from the database
    return {"name": db["name"], "plan": db["plan"]}

def put():
    cache["session"] = assemble()
    print("put", cache["session"])

def get():  # read the object back from cache
    print("get", cache.get("session"))

def change(field, val):  # remove the object if its underlying data changed
    db[field] = val
    cache.pop("session", None)
    print("changed", field, "cache", cache)

def worker():  # assemble objects by consuming the latest cached object
    latest = cache["session"]
    page = {"user": latest["name"], "plan": latest["plan"]}
    print("worker", page)

put()
get()
worker()
change("plan", "pro")
get()
put()
worker()
# put {'name': 'ada', 'plan': 'free'}
# get {'name': 'ada', 'plan': 'free'}
# worker {'user': 'ada', 'plan': 'free'}
# changed plan cache {}
# get None
# put {'name': 'ada', 'plan': 'pro'}
# worker {'user': 'ada', 'plan': 'pro'}
```

Suggestions of what to cache: User sessions, Fully rendered web pages,
Activity streams, User graph data. See [Caching](../caching/README.md),
[Caching patterns](../caching-patterns/README.md), and
[Query-level caching](../query-level-caching/README.md).

Sources: [donnemartin/system-design-primer](https://github.com/donnemartin/system-design-primer)
(Cache; Cache: Caching at the object level).
