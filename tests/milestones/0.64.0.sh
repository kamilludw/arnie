#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
DO IT LEARN IT WELL REPLY(PATH: string, ID: int) bytes
    WHAT IF THIS IS A DREAM PATH == "/stop"
        STAY HERE _, ISSUE = ioHttpStop(ID)
        WHAT IF THIS IS A DREAM ISSUE != NO CHANCE
            TAKE IT BACK bytes.encode("bad")
    TAKE IT BACK bytes.encode(PATH)

DO IT LEARN IT WELL RUN() int
    STAY HERE S, OPEN = ioTcpListen(0)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK -1
    STAY HERE PORT, QUERY = ioTcpPort(S)
    WHAT IF THIS IS A DREAM QUERY != NO CHANCE
        TAKE IT BACK -2
    STAY HERE WRITE = ioStdout(bytes.encode("{PORT}\n"))
    WHAT IF THIS IS A DREAM WRITE != NO CHANCE
        TAKE IT BACK -3
    STAY HERE N, ERR = ioHttpServe(S, 2, 4, 5000, REPLY)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK -4
    TAKE IT BACK N

IT'S SHOWTIME
    TALK TO THE HAND RUN()
ARN
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -Fq 'E004: expected SCREAMING_SNAKE_CASE, try IO_HTTP_STOP' err; then
        echo 'RED: ioHttpStop rejected before the handler can drain concurrent requests'
        exit 1
    fi
    exit 2
}
"$1" fmt main.arn --check || exit 2
"$1" build main.arn -o main || exit 2
python3 - <<'PY' || exit 2
import socket, subprocess, select
from http.client import HTTPResponse
p = subprocess.Popen(["./main"], stdout=subprocess.PIPE)
try:
    assert select.select([p.stdout], [], [], 5)[0]
    address = ("127.0.0.1", int(p.stdout.readline()))
    def response(conn, body):
        with HTTPResponse(conn) as r:
            r.begin()
            assert r.status == 200 and r.read() == body
    with socket.create_connection(address, 4) as first, socket.create_connection(address, 4) as second:
        first.sendall(b"GET /slow HTTP/1.1\r\nHost: localhost\r\n")
        with socket.create_connection(address, 4) as queued:
            queued.sendall(b"GET /extra HTTP/1.1\r\nHost: localhost\r\n\r\n")
            assert not select.select([queued], [], [], 0.15)[0]
        second.sendall(b"GET /stop HTTP/1.1\r\nHost: localhost\r\n\r\n")
        response(second, b"/stop")
        first.sendall(b"\r\n")
        response(first, b"/slow")
    out, _ = p.communicate(timeout=3)
    assert p.returncode == 0 and out == b"2\n", out
finally:
    p.kill()
    p.wait()
PY
