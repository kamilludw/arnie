#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
DO IT LEARN IT WELL FETCH(PORT: int) bool
    STAY HERE C, OPEN = ioTcpConnect(PORT, 3000)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE CODE, GET = ioHttpGet(C, "/start", 3000)
    WHAT IF THIS IS A DREAM GET != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE NEXT, ISSUE = ioHttpLocation(C)
    WHAT IF THIS IS A DREAM ISSUE != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE EMPTY, READ = ioHttpRead(C, 1)
    WHAT IF THIS IS A DREAM READ != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE OK, FOLLOW = ioHttpGet(C, NEXT, 3000)
    WHAT IF THIS IS A DREAM FOLLOW != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE A, FIRST = ioHttpRead(C, 1)
    WHAT IF THIS IS A DREAM FIRST != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE B, SECOND = ioHttpRead(C, 1)
    WHAT IF THIS IS A DREAM SECOND != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE CLOSED = ioClose(C)
    TAKE IT BACK CODE == 302 && NEXT == "/end" && bytes.length(EMPTY) == 0 && OK == 200 && A == bytes.encode("a") && B == bytes.encode("b") && CLOSED == NO CHANCE

IT'S SHOWTIME
    TALK TO THE HAND FETCH(PLACEHOLDER)
ARN
sed 's/PLACEHOLDER/1/' main.arn >probe.arn || exit 2
"$1" emit-c probe.arn >probe.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -Fxq 'probe.arn:5:27: E004: expected SCREAMING_SNAKE_CASE, try IO_HTTP_GET' err; then
        echo 'RED: ioHttpGet rejected before redirect and streamed reads'
        exit 1
    fi
    exit 2
}
"$1" fmt probe.arn --check || exit 2
python3 - "$1" <<'PY' || exit 2
from pathlib import Path
import socket, subprocess, sys
with socket.socket() as server:
    server.bind(("127.0.0.1", 0))
    server.listen()
    server.settimeout(5)
    port = server.getsockname()[1]
    path = Path("main.arn")
    path.write_text(path.read_text().replace("PLACEHOLDER", str(port)))
    subprocess.run([sys.argv[1], "build", path, "-o", "main"], check=True)
    with subprocess.Popen(["./main"], stdout=subprocess.PIPE) as p:
        conn, _ = server.accept()
        with conn, conn.makefile("rb") as stream:
            conn.settimeout(5)
            for target, response in [
                ("start", b"302 Found\r\nLocation: /end\r\nContent-Length: 0\r\n\r\n"),
                ("end", b"200 OK\r\nContent-Length: 2\r\n\r\nab"),
            ]:
                assert stream.readline() == f"GET /{target} HTTP/1.1\r\n".encode()
                assert stream.readline() == f"Host: 127.0.0.1:{port}\r\n".encode()
                assert stream.readline() == b"\r\n"
                conn.sendall(b"HTTP/1.1 " + response)
        output, _ = p.communicate(timeout=5)
        assert p.returncode == 0 and output == b"AFFIRMATIVE\n", output
PY
