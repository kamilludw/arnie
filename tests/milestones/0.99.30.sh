#!/bin/sh
set -eu
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
DO IT LEARN IT WELL REPLY(PATH: string, ID: int) bytes
    WHAT IF THIS IS A DREAM PATH == "/bounds"
        STAY HERE _, _ = ioHttpStop(ID)
        STAY HERE _ = bytes.at(bytes.encode(PATH), 7)
    WHAT IF THIS IS A DREAM PATH == "/overflow"
        STAY HERE _ = 9223372036854775807 + ID
    TAKE IT BACK bytes.encode(PATH)

DO IT LEARN IT WELL SERVE() int
    STAY HERE S, OPEN = ioTcpListen(0)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK -1
    STAY HERE PORT, QUERY = ioTcpPort(S)
    WHAT IF THIS IS A DREAM QUERY != NO CHANCE
        TAKE IT BACK -2
    STAY HERE WRITE = ioStdout(bytes.encode("{PORT}\n"))
    WHAT IF THIS IS A DREAM WRITE != NO CHANCE
        TAKE IT BACK -3
    STAY HERE N, ERR = ioHttpServe(S, 1, 3, 5000, REPLY)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK -4
    TAKE IT BACK N

IT'S SHOWTIME
    TALK TO THE HAND SERVE()
ARN
"$1" check main.arn || exit 2
"$1" build main.arn -o listener || exit 2
python3 - <<'PY'
import socket
import subprocess
import sys

failure = b"HTTP/1.1 500 Internal Server Error\r\nConnection: close\r\nContent-Length: 0\r\n\r\n"
success = b"HTTP/1.1 200 OK\r\nConnection: close\r\nContent-Length: 3\r\n\r\n/ok"
try:
    with subprocess.Popen(["./listener"], stdout=subprocess.PIPE, stderr=subprocess.PIPE) as p:
        try:
            port = int(p.stdout.readline())
            for path, expected in [("bounds", failure), ("overflow", failure), ("ok", success)]:
                with socket.create_connection(("127.0.0.1", port), 5) as s:
                    s.sendall(f"GET /{path} HTTP/1.1\r\nHost: a\r\n\r\n".encode())
                    with s.makefile("rb") as stream:
                        reply = stream.read()
                if path == "bounds" and not reply and p.wait(timeout=5) == 1 and (
                        p.stderr.read() == b"line 4: byte range out of bounds\n"):
                    print("RED: a handler bounds trap terminates the listener without a 500")
                    sys.exit(1)
                if reply != expected:
                    raise ValueError(reply)
            out, err = p.communicate(timeout=6)
            if (out, err, p.returncode) != (b"1\n", b"", 0):
                raise ValueError((out, err, p.returncode))
        finally:
            if p.poll() is None:
                p.kill()
except Exception as error:
    print(repr(error), file=sys.stderr)
    sys.exit(2)
PY
