"""Exercise generated clients over ephemeral loopback under ASan and UBSan."""
from pathlib import Path
import socket
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp, socket.socket() as server:
    server.bind(("127.0.0.1", 0))
    server.listen()
    server.settimeout(5)
    path = Path(tmp) / "main.arn"
    for statement, code in [
        ('STAY HERE _, _ = ioHttpGet(1, 4, 1)', 'E010'),
        ('STAY HERE _, _ = ioHttpRead(1)', 'E021'),
        ('STAY HERE N, _ = ioHttpGet(1, "/", 1)', 'E020'),
        ('STAY HERE N, E = ioHttpLocation(1)\n    TALK TO THE HAND N', 'E010'),
        ('STAY HERE _, _ = ioHttpRead(1, 2)', 'E018'),
    ]:
        prefix = "IT'S SHOWTIME\n    "
        suffix = "\n"
        if code == 'E018':
            prefix = "LEARN IT WELL PURE() int\n    "
            suffix = "\n    TAKE IT BACK 1\n\nIT'S SHOWTIME\n    TALK TO THE HAND PURE()\n"
        path.write_text(prefix + statement + suffix)
        p = subprocess.run([compiler, "check", path], capture_output=True, text=True)
        assert p.returncode == 1 and code in p.stderr, p

    path.write_text(f"""DO IT LEARN IT WELL ARG(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

DO IT LEARN IT WELL GET() int
    STAY HERE C, OPEN = ioTcpConnect({server.getsockname()[1]}, 2000)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK -1
    STAY HERE _, BAD = ioHttpGet(C, "/x\\n", 1)
    WHAT IF THIS IS A DREAM BAD == NO CHANCE
        TAKE IT BACK -2
    STAY HERE STATUS, ISSUE = ioHttpGet(ARG(C), "/", ARG(500))
    WHAT IF THIS IS A DREAM ISSUE != NO CHANCE
        WHAT IF THIS IS A DREAM ISSUE == IoError.Timeout
            TAKE IT BACK -3
        WHAT IF THIS IS A DREAM ISSUE == IoError.Read
            TAKE IT BACK -4
        TAKE IT BACK -5
    STAY HERE _, INVALID = ioHttpRead(C, 65537)
    WHAT IF THIS IS A DREAM INVALID == NO CHANCE
        TAKE IT BACK -6
    STAY HERE _, RAW = ioTcpRead(C, 1, 0)
    WHAT IF THIS IS A DREAM RAW == NO CHANCE
        TAKE IT BACK -7
    STAY HERE DATA, READ = ioHttpRead(C, 65536)
    WHAT IF THIS IS A DREAM READ != NO CHANCE
        TAKE IT BACK -8
    TALK TO THE HAND bytes.length(DATA)
    WHAT IF THIS IS A DREAM STATUS == 206
        STAY HERE CANCEL = ioClose(C)
        STAY HERE _, STALE = ioHttpRead(C, 1)
        WHAT IF THIS IS A DREAM STALE == NO CHANCE
            TAKE IT BACK -9
        WHAT IF THIS IS A DREAM CANCEL == NO CHANCE
            TAKE IT BACK 206
        TAKE IT BACK -9
    STAY HERE END, MORE = ioHttpRead(C, 1)
    WHAT IF THIS IS A DREAM MORE != NO CHANCE
        WHAT IF THIS IS A DREAM MORE == IoError.Read
            TAKE IT BACK -10
        WHAT IF THIS IS A DREAM MORE == IoError.Timeout
            TAKE IT BACK -11
        TAKE IT BACK -12
    TAKE IT BACK STATUS + bytes.length(END)

IT'S SHOWTIME
    TALK TO THE HAND GET()
""")
    c = path.with_suffix(".c")
    with c.open("wb") as out:
        subprocess.run([compiler, "emit-c", path], stdout=out, check=True)
    exe = path.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", c, "-o", exe], check=True)
    for response, eof, expected in [
        (b"", False, [-3]),
        (b"204 No Content\r\n\r\n", False, [0, 204]),
        (b"200 OK\r\nContent-Length: 3\r\n\r\na", True, [1, -10]),
        (b"200 OK\r\nContent-Length: 3\r\n\r\na", False, [1, -11]),
        (b"206 Partial\r\nContent-Length: 3\r\n\r\na", False, [1, 206]),
        (b"200 OK\r\ntransfer-encoding: chunked\r\n\r\n1\r\na\r\n0\r\n\r\n", False, [1, 200]),
        (b"200 OK\r\n\r\na", True, [1, 200]),
        (b"200 OK\r\nContent-Length: 1\r\nContent-Length: 2\r\n\r\n", False, [-4]),
        (b"200 OK\r\nContent-Length: 0\r\nTransfer-Encoding: chunked\r\n\r\n", False, [-4]),
        (b"200 OK\r\nX: " + b"z" * 9000 + b"\r\n\r\n", True, [-4]),
    ]:
        with subprocess.Popen([exe], stdout=subprocess.PIPE) as p:
            conn, _ = server.accept()
            with conn:
                conn.settimeout(4)
                request = b""
                while not request.endswith(b"\r\n\r\n"):
                    block = conn.recv(512)
                    assert block
                    request += block
                assert request.startswith(b"GET / HTTP/1.1\r\n")
                if response:
                    conn.sendall(b"HTTP/1.1 " + response)
                if eof:
                    conn.shutdown(socket.SHUT_WR)
                output, _ = p.communicate(timeout=4)
                assert p.returncode == 0 and list(map(int, output.split())) == [1, 500] + expected, (response[:60], output)

    example = Path("examples/network/http.arn")
    subprocess.run([compiler, "fmt", example, "--check"], check=True)
    p = subprocess.run([compiler, "run", example], capture_output=True, timeout=10, check=True)
    assert p.stdout == Path("tests/output/http.txt").read_bytes() and not p.stderr
