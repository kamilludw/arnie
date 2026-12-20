"""Checked server signatures, cancellation and malformed loopback requests."""
from pathlib import Path
import socket
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
handler = """DO IT LEARN IT WELL REPLY(PATH: string, ID: int) bytes
    STAY HERE STOPPED, ISSUE = ioHttpCancelled(ID)
    WHAT IF THIS IS A DREAM ISSUE != NO CHANCE
        TAKE IT BACK bytes.encode("bad")
    WHAT IF THIS IS A DREAM STOPPED != 0
        TAKE IT BACK bytes.encode("cancelled")
    TAKE IT BACK bytes.encode(PATH)

"""
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / 'main.arn'
    call = 'ioHttpServe(1, 2, 3, 4, REPLY)'
    for statement, code in [
        ('STAY HERE _, _ = ioHttpCancelled("x")', 'E010'),
        ('STAY HERE _, _ = ioHttpStop()', 'E021'),
        ('STAY HERE _, _ = ioHttpServe(1, 2, 3, 4, 0)', 'E010'),
        (f'STAY HERE N, _ = {call}', 'E020'),
        (f'STAY HERE N, E = {call}\n    TALK TO THE HAND N', 'E010'),
        (f'STAY HERE _, _ = {call}', 'E018'),
    ]:
        program = handler + "IT'S SHOWTIME\n    " + statement + "\n"
        if code == 'E018':
            program = handler + "LEARN IT WELL F() int\n    " + statement + """
    TAKE IT BACK 0

IT'S SHOWTIME
    TALK TO THE HAND F()
"""
        path.write_text(program)
        p = subprocess.run([compiler, 'check', path], capture_output=True, text=True)
        assert p.returncode == 1 and code in p.stderr, p

    path.write_text(handler + """DO IT LEARN IT WELL ARG(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

DO IT LEARN IT WELL SERVE() int
    STAY HERE S, OPEN = ioTcpListen(0)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK -1
    STAY HERE PORT, QUERY = ioTcpPort(S)
    WHAT IF THIS IS A DREAM QUERY != NO CHANCE
        TAKE IT BACK -2
    STAY HERE WRITE = ioStdout(bytes.encode("{PORT}\\n"))
    WHAT IF THIS IS A DREAM WRITE != NO CHANCE
        TAKE IT BACK -3
    STAY HERE _, INVALID = ioHttpServe(S, 33, 1, 10, REPLY)
    WHAT IF THIS IS A DREAM INVALID == NO CHANCE
        TAKE IT BACK -4
    STAY HERE N, ERR = ioHttpServe(S, ARG(2), ARG(3), ARG(800), REPLY)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK -5
    STAY HERE _, OLD = ioHttpCancelled(2)
    WHAT IF THIS IS A DREAM OLD == NO CHANCE
        TAKE IT BACK -6
    TAKE IT BACK N

IT'S SHOWTIME
    TALK TO THE HAND SERVE()
""")
    exe = path.with_suffix("")
    c = path.with_suffix(".c")
    with c.open("wb") as out:
        subprocess.run([compiler, "emit-c", path], stdout=out, check=True)
    subprocess.run(["cc", "-std=c17", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", c, "-o", exe], check=True)
    p = subprocess.Popen([exe], stdout=subprocess.PIPE)
    try:
        addr = ("127.0.0.1", int(p.stdout.readline()))
        with socket.create_connection(addr, 4) as slow:
            slow.sendall(b"GET /")
            for payload in [b"GET / HTTP/1.1\r\nHost: a\r\nContent-Length: 1\r\n\r\n",
                            b"GET /ok HTTP/1.1\r\nHost: a\r\n\r\n"]:
                with socket.create_connection(addr, 4) as client:
                    client.sendall(payload)
                    with client.makefile("rb") as f:
                        response = f.read()
                    if b"/ok" in payload:
                        assert response.endswith(b"\r\n\r\n/ok"), response
                    else:
                        assert not response, response
            assert slow.recv(1) == b""
        out, _ = p.communicate(timeout=4)
        assert p.returncode == 0 and out == b"2\n3\n800\n1\n", out
    finally:
        p.kill()
        p.wait()

example = Path('examples/network/server.arn')
subprocess.run([compiler, "fmt", example, "--check"], check=True)
p = subprocess.run([compiler, "run", example], capture_output=True, check=True, timeout=15)
assert p.stdout == Path("tests/output/server.txt").read_bytes() and not p.stderr
