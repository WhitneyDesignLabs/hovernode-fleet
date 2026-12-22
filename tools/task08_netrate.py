"""Task 8: the Pi's Ethernet rate, both ways, over plain TCP (no SSH cipher in the way).
On the Pi:  python3 task08_netrate.py serve [port]          (one download and one upload, then it exits)
On the PC:  python  task08_netrate.py measure <pi ip> [port] [megabytes]
Prints Mbit/s for Pi -> PC and PC -> Pi."""
import socket
import sys
import time

CHUNK = b"\0" * 65536


def serve(port):
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("0.0.0.0", port))
    s.listen(1)
    for _ in range(2):
        c, _ = s.accept()
        mode, n = c.recv(64).decode().split()
        n = int(n)
        if mode == "down":                       # Pi sends n bytes
            sent = 0
            while sent < n:
                sent += c.send(CHUNK[: min(len(CHUNK), n - sent)])
        else:                                    # Pi receives n bytes
            got = 0
            while got < n:
                d = c.recv(65536)
                if not d:
                    break
                got += len(d)
            c.sendall(b"ok")
        c.close()


def measure(host, port, mb):
    n = mb * 1_000_000
    c = socket.create_connection((host, port))
    c.sendall(f"down {n}".ljust(64).encode())
    t0, got = time.perf_counter(), 0
    while got < n:
        d = c.recv(65536)
        if not d:
            break
        got += len(d)
    down = got * 8 / (time.perf_counter() - t0) / 1e6
    c.close()
    time.sleep(0.5)
    c = socket.create_connection((host, port))
    c.sendall(f"up {n}".ljust(64).encode())
    t0, sent = time.perf_counter(), 0
    while sent < n:
        sent += c.send(CHUNK[: min(len(CHUNK), n - sent)])
    c.recv(2)
    up = n * 8 / (time.perf_counter() - t0) / 1e6
    c.close()
    print(f"Pi -> PC {down:.1f} Mbit/s, PC -> Pi {up:.1f} Mbit/s ({mb} MB each way)")


if __name__ == "__main__":
    if sys.argv[1] == "serve":
        serve(int(sys.argv[2]) if len(sys.argv) > 2 else 5201)
    else:
        measure(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 5201,
                int(sys.argv[4]) if len(sys.argv) > 4 else 30)
