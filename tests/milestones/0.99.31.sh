#!/bin/sh
set -eu
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
DO IT LEARN IT WELL WAIT_FOR_CLOSE(ID: int) bytes
    STAY HERE DONE, ERR = ioHttpCancelled(ID)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK bytes.encode("invalid")
    WHAT IF THIS IS A DREAM DONE == 1
        TAKE IT BACK bytes.encode("closed")
    TAKE IT BACK WAIT_FOR_CLOSE(ID)

DO IT LEARN IT WELL REPLY(PATH: string, ID: int) bytes
    WHAT IF THIS IS A DREAM PATH == "/slow"
        STAY HERE _ = ioStdout(bytes.encode("ready\n"))
        TAKE IT BACK WAIT_FOR_CLOSE(ID)
    TAKE IT BACK bytes.encode(PATH)

DO IT LEARN IT WELL SERVE() int
    STAY HERE S, OPEN = ioTcpListen(0)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK -1
    STAY HERE PORT, QUERY = ioTcpPort(S)
    WHAT IF THIS IS A DREAM QUERY != NO CHANCE
        TAKE IT BACK -2
    STAY HERE _ = ioStdout(bytes.encode("{PORT}\n"))
    STAY HERE N, ERR = ioHttpServeParallel(S, 2, 2, 15000, REPLY)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK -3
    TAKE IT BACK N

IT'S SHOWTIME
    TALK TO THE HAND SERVE()
ARN
status=0
"$1" check main.arn >out 2>err || status=$?
if [ "$status" = 1 ] && [ ! -s out ] &&
    grep -Fxq 'main.arn:23:24: E004: expected SCREAMING_SNAKE_CASE, try IO_HTTP_SERVE_PARALLEL' err; then
    echo 'RED: cannot serve a second request while the first handler awaits peer closure'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || { cat err >&2; exit 2; }
"$1" build main.arn -o listener || exit 2
python3 - <<'PY'
import select
import socket
import subprocess
import sys

def line():
    if not select.select([p.stdout], [], [], 5)[0]:
        raise TimeoutError("listener")
    return p.stdout.readline()

def request(path):
    s = socket.create_connection(("127.0.0.1", port), 5)
    s.sendall(b"GET /" + path + b" HTTP/1.1\r\nHost: a\r\n\r\n")
    return s

def expect(s, body):
    with s.makefile("rb") as stream:
        response = stream.read()
    header = b"HTTP/1.1 200 OK\r\nConnection: close\r\nContent-Length: %d\r\n\r\n" % len(body)
    if response != header + body:
        raise ValueError(response)

try:
    with subprocess.Popen(["./listener"], stdout=subprocess.PIPE, stderr=subprocess.PIPE) as p:
        try:
            port = int(line())
            with request(b"slow") as slow:
                if line() != b"ready\n":
                    raise ValueError("slow request did not start")
                with request(b"fast") as fast:
                    expect(fast, b"/fast")
                slow.shutdown(socket.SHUT_WR)
                expect(slow, b"closed")
            out, err = p.communicate(timeout=5)
            if (out, err, p.returncode) != (b"2\n", b"", 0):
                raise ValueError((out, err, p.returncode))
        finally:
            if p.poll() is None:
                p.kill()
except Exception as error:
    print(repr(error), file=sys.stderr)
    sys.exit(2)
PY
