# TCP vs UDP

Learning evidence for Day 63 system design. Not part of the Chief of Staff
install. The installer does not copy this folder.

TCP is a connection-oriented protocol over an IP network. Connection is
established and terminated using a handshake. All packets sent are
guaranteed to reach the destination in the original order and without
corruption through sequence numbers and checksum fields for each packet,
and acknowledgement packets and automatic retransmission. If the sender
does not receive a correct response, it will resend the packets. If there
are multiple timeouts, the connection is dropped. TCP also implements
flow control and congestion control. These guarantees cause delays and
generally result in less efficient transmission than UDP.

UDP is connectionless. Datagrams (analogous to packets) are guaranteed
only at the datagram level. Datagrams might reach their destination out
of order or not at all. UDP does not support congestion control. Without
the guarantees that TCP support, UDP is generally more efficient. UDP can
broadcast, sending datagrams to all devices on the subnet. This is useful
with DHCP because the client has not yet received an IP address, thus
preventing a way for TCP to stream without the IP address.

```
TCP                                    UDP
  connection-oriented                  connectionless
  handshake                            datagrams
    |                                    |
    v                                    v
  original order                       might be out of order
  without corruption                   or not at all
  acknowledgement, retransmission      no congestion control
  flow control, congestion control     can broadcast
  delays; generally less efficient     generally more efficient
```

```python
# Toy TCP stream vs UDP datagrams, not sockets. python3 - <<'PY' ... PY
# lists as stand-ins. no threads, no clock, no randomness.

tcp = []  # packets in original order
udp = []  # datagrams

def tcp_send(data):
    tcp.append(data)  # original order, without corruption
    print("tcp send", data)

def tcp_recv():
    stream = "".join(tcp)  # original order, without corruption
    print("tcp recv", stream)
    return stream

def udp_send(data):
    udp.append(data)
    print("udp send", data)

def udp_recv(order):
    # toy stand-in: might reach out of order or not at all
    got = [udp[i] for i in order]
    print("udp recv", " ".join(got))
    return got

tcp_send("HELLO")
tcp_send("WORLD")
tcp_recv()
udp_send("HELLO")
udp_send("WORLD")
udp_recv([1, 0])  # out of order
udp_recv([1])     # WORLD only; HELLO not at all
# tcp send HELLO
# tcp send WORLD
# tcp recv HELLOWORLD
# udp send HELLO
# udp send WORLD
# udp recv WORLD HELLO
# udp recv WORLD
```

TCP is useful for applications that require high reliability but are less
time critical. Some examples include web servers, database info, SMTP, FTP,
and SSH. UDP is less reliable but works well in real time use cases such
as VoIP, video chat, streaming, and realtime multiplayer games. Use TCP
over UDP when you need all of the data to arrive intact, or you want to
automatically make a best estimate use of the network throughput. Use UDP
over TCP when you need the lowest latency, late data is worse than loss of
data, or you want to implement your own error correction. See
[Communication](../communication/README.md) and
[Networking fundamentals](../networking-fundamentals/README.md).

Sources: [donnemartin/system-design-primer](https://github.com/donnemartin/system-design-primer)
(Communication: Transmission control protocol (TCP); Communication: User datagram protocol (UDP)).
