"""Queue HTTP requests behind a pipe barrier. Pass the tag first for paired runs."""
from contextlib import ExitStack
import errno
from pathlib import Path
import select
import socket
import subprocess
import sys
import tempfile
import time

source = r"""DO IT LEARN IT WELL REPLY(PATH: string, ID: int) bytes
    STAY HERE _, STATUS = ioHttpCancelled(ID)
    WHAT IF THIS IS A DREAM STATUS != NO CHANCE
        trap("handler")
    TAKE IT BACK bytes.encode(PATH)

IT'S SHOWTIME
    STAY HERE S, OPEN = ioTcpListen(0)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        trap("listen")
    STAY HERE PORT, QUERY = ioTcpPort(S)
    WHAT IF THIS IS A DREAM QUERY != NO CHANCE
        trap("port")
    STAY HERE _ = ioStdout(bytes.encode("{PORT}\n"))
    STAY HERE SIGNAL, READ = ioRead("/dev/stdin")
    WHAT IF THIS IS A DREAM READ != NO CHANCE
        trap("barrier")
    STAY HERE N, ERR = ioHttpServeParallel(S, 2, bytes.length(SIGNAL), 3000, REPLY)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        trap("serve")
    WHAT IF THIS IS A DREAM ioClose(S) != NO CHANCE
        trap("close")
    STAY HERE AGAIN, BIND = ioTcpListen(PORT)
    WHAT IF THIS IS A DREAM BIND != NO CHANCE
        trap("restart")
    WHAT IF THIS IS A DREAM ioClose(AGAIN) != NO CHANCE
        trap("close again")
    TALK TO THE HAND N
"""
deadline = 0.25


def queue(clients, port):
    pending = set(clients)
    live = set()
    refused = 0
    end = time.monotonic() + deadline
    for s in clients:
        s.setblocking(False)
        result = s.connect_ex(("127.0.0.1", port))
        assert result in (0, errno.EINPROGRESS), result
    # A socket can finish connecting and then reset when the queue overflows.
    while time.monotonic() < end:
        readable, writable, _ = select.select(list(live), list(pending), [],
                                              max(0, end - time.monotonic()))
        for s in writable:
            pending.remove(s)
            error = s.getsockopt(socket.SOL_SOCKET, socket.SO_ERROR)
            if error in (errno.ECONNRESET, errno.ECONNREFUSED):
                refused += 1
                continue
            assert not error, error
            try:
                s.sendall(b"GET " + clients[s] + b" HTTP/1.1\r\nHost: localhost\r\n\r\n")
                live.add(s)
            except (ConnectionResetError, BrokenPipeError):
                refused += 1
        for s in readable:
            try:
                early = s.recv(1)
                assert not early, "response before accept"
            except ConnectionResetError:
                pass
            live.remove(s)
            refused += 1
    for s in pending:
        s.close()
    return live, refused, len(pending)


def burst(server, size):
    with ExitStack() as stack:
        p = stack.enter_context(subprocess.Popen(
            [server], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE))
        stack.callback(p.kill)
        assert select.select([p.stdout], [], [], 5)[0]
        port = int(p.stdout.readline())
        clients = {stack.enter_context(socket.socket()): f"/{i}".encode() for i in range(size)}
        live, refused, expired = queue(clients, port)
        assert live and len(live) + refused + expired == size
        out, err = p.communicate(b"+" * len(live), timeout=6)
        assert not p.returncode and not err and out == f"{len(live)}\n".encode(), (out, err)
        for s in live:
            s.settimeout(1)
            body = clients[s]
            with s.makefile("rb") as f:
                reply = f.read()
            header = b"HTTP/1.1 200 OK\r\nConnection: close\r\nContent-Length: %d\r\n\r\n"
            assert reply == header % len(body) + body, reply
        return int(out), refused, expired


with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "server.arn"
    path.write_text(source)
    servers = []
    for i, compiler in enumerate(sys.argv[1:]):
        server = Path(tmp) / f"server{i}"
        subprocess.run([compiler, "fmt", path, "--check"], check=True)
        code = subprocess.check_output([compiler, "emit-c", path])
        assert code == subprocess.check_output([compiler, "emit-c", path])
        subprocess.run([compiler, "build", path, "-o", server, "--release"], check=True)
        servers.append(server)
    assert len(servers) in (1, 2)
    for size in (16, 17, 32, 64):
        for iteration in range(3 if len(servers) == 2 else 1):
            for server in servers[::-1] if iteration % 2 else servers:
                result = burst(server, size)
                print(server.name, size, "accepted/refused or reset/timed out", result)
                if server == servers[-1]:
                    assert result == (size, 0, 0)
