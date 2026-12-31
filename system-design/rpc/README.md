# RPC

Learning evidence for Day 66 system design. Not part of the Chief of Staff
install. The installer does not copy this folder.

In an RPC, a client causes a procedure to execute on a different address
space, usually a remote server. The procedure is coded as if it were a
local procedure call, abstracting away the details of how to communicate
with the server from the client program. Remote calls are usually slower
and less reliable than local calls so it is helpful to distinguish RPC
calls from local calls. Popular RPC frameworks include Protobuf, Thrift,
and Avro.

RPC is a request-response protocol. The client program calls the client
stub procedure. The parameters are pushed onto the stack like a local
procedure call.

```
client program
  |
  |  calls client stub; parameters pushed onto the stack like a local procedure call
  v
client stub procedure: marshals (packs) procedure id and arguments into a request message
  |
  v
client communication module: OS sends the message from the client to the server
  |
  v
server communication module: OS passes the incoming packets to the server stub procedure
  |
  v
server stub procedure: unmarshalls the results, calls the server procedure matching
                       the procedure id and passes the given arguments
  |
  |  server response repeats the steps above in reverse order
  v
client program

Sample RPC calls:
GET /someoperation?data=anId
POST /anotheroperation
{ "data":"anId"; "anotherdata": "another value" }
```

```python
# Toy RPC request/response, not a network. python3 - <<'PY' ... PY
# dict of procedures as stand-in. no threads, no clock, no randomness, no network.

def someoperation(data):
    return data

def anotheroperation(data, anotherdata):
    return data + "/" + anotherdata

procs = {
    "someoperation": someoperation,
    "anotheroperation": anotheroperation,
}

def marshal(proc_id, args):
    return proc_id + "|" + ",".join(args)  # packs procedure id and arguments

def unmarshal(msg):
    pid, packed = msg.split("|", 1)
    return pid, packed.split(",")

def rpc(proc_id, *args):
    req = marshal(proc_id, args)  # client stub
    pid, arguments = unmarshal(req)  # server stub unmarshalls
    out = procs[pid](*arguments)  # matching procedure
    print(req, out)

rpc("someoperation", "anId")
rpc("anotheroperation", "anId", "another value")
# someoperation|anId anId
# anotheroperation|anId,another value anId/another value
```

RPC is focused on exposing behaviors. RPCs are often used for performance
reasons with internal communications, as you can hand-craft native calls to
better fit your use cases. HTTP APIs following REST tend to be used more
often for public APIs. Disadvantages: RPC clients become tightly coupled to
the service implementation; a new API must be defined for every new
operation or use case; it can be difficult to debug RPC; you might not be
able to leverage existing technologies out of the box. For example, it
might require additional effort to ensure RPC calls are properly cached on
caching servers such as Squid. See
[Communication](../communication/README.md).

Sources: [donnemartin/system-design-primer](https://github.com/donnemartin/system-design-primer)
(Communication: Remote procedure call (RPC)).
