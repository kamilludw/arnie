"""Check framed exchanges on real loopback sockets, including pre-dispatch rejection."""
from pathlib import Path
import os
import socket
import subprocess
import sys
import tempfile
import time

compiler = Path(sys.argv[1]).resolve()
program = r'''DO IT LEARN IT WELL REQUEST_ID(ID: int) int
    TALK TO THE HAND "id"
    TAKE IT BACK ID

DO IT LEARN IT WELL TRACE(TEXT: string) string
    TALK TO THE HAND TEXT
    TAKE IT BACK TEXT

DO IT LEARN IT WELL REPLY(PATH: string, ID: int) bytes
    TALK TO THE HAND PATH
    STAY HERE METHOD, M = ioHttpMethod(ID)
    WHAT IF THIS IS A DREAM M != NO CHANCE
        TAKE IT BACK bytes.encode("method")
    STAY HERE VALUE, H = ioHttpHeader(ID, "x-tag")
    WHAT IF THIS IS A DREAM H != NO CHANCE
        TAKE IT BACK bytes.encode("header")
    STAY HERE TAGS, ALL = ioHttpHeaderValues(REQUEST_ID(ID), TRACE("X-TaG"))
    WHAT IF THIS IS A DREAM ALL != NO CHANCE
        TAKE IT BACK bytes.encode("values")
    TALK TO THE HAND list.length(TAGS)
    REPEAT TAG in TAGS
        TALK TO THE HAND "[{TAG}]"
    STAY HERE _, WRONG = ioHttpHeaderValues(ID - 1, "X-Tag")
    STAY HERE _, EMPTY = ioHttpHeaderValues(ID, "")
    STAY HERE _, INVALID = ioHttpHeaderValues(ID, "X Tag")
    WHAT IF THIS IS A DREAM WRONG == NO CHANCE
        TAKE IT BACK bytes.encode("id")
    WHAT IF THIS IS A DREAM EMPTY == NO CHANCE
        TAKE IT BACK bytes.encode("empty")
    WHAT IF THIS IS A DREAM INVALID == NO CHANCE
        TAKE IT BACK bytes.encode("invalid")
    WHAT IF THIS IS A DREAM WRONG != IoError.Argument || EMPTY != IoError.Argument || INVALID != IoError.Argument
        TAKE IT BACK bytes.encode("argument")
    STAY HERE DATA, B = ioHttpBody(ID)
    WHAT IF THIS IS A DREAM B != NO CHANCE
        TAKE IT BACK bytes.encode("body")
    STAY HERE _, S = ioHttpStatus(ID, 201)
    WHAT IF THIS IS A DREAM S != NO CHANCE
        TAKE IT BACK bytes.encode("status")
    STAY HERE _, R = ioHttpAddHeader(ID, TRACE("X-Method"), TRACE(METHOD))
    WHAT IF THIS IS A DREAM R != NO CHANCE
        TAKE IT BACK bytes.encode("response")
    STAY HERE _, T = ioHttpAddHeader(ID, "X-Value", VALUE)
    WHAT IF THIS IS A DREAM T != NO CHANCE
        TAKE IT BACK bytes.encode("value")
    STAY HERE _, BAD = ioHttpAddHeader(ID, "X-Bad", "a\r\nInjected: yes")
    WHAT IF THIS IS A DREAM BAD == NO CHANCE
        TAKE IT BACK bytes.encode("injected")
    STAY HERE _, SIZE = ioHttpAddHeader(ID, "content-Length", "5")
    WHAT IF THIS IS A DREAM SIZE == NO CHANCE
        TAKE IT BACK bytes.encode("length")
    STAY HERE _, CODE = ioHttpStatus(ID, 600)
    WHAT IF THIS IS A DREAM CODE == NO CHANCE
        TAKE IT BACK bytes.encode("code")
    WHAT IF THIS IS A DREAM METHOD == "HEAD"
        TAKE IT BACK bytes.encode("secret")
    TAKE IT BACK DATA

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
    STAY HERE N, ERR = ioHttpServe(S, 2, 10, 5000, REPLY)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK -4
    TAKE IT BACK N

IT'S SHOWTIME
    TALK TO THE HAND RUN()
'''

limit = bytes(range(256)) * 256
post = b"POST / HTTP/1.1\r\nHost: a\r\nX-Tag:  test \t\r\n"
length = b"Content-Length: "
full = post + length + b"65536\r\n\r\n"
cases = [(post + h + b"\r\n\r\n", None) for h in (
    length + b"0\r\ncontent-length: 0", length + b"0\r\nTransfer-Encoding: chunked",
    length + b"65537", length + b"18446744073709551616", b"X-A: bad\nname",
    b"Bad Name: x", b"Host: b")]
cases += [(post.replace(b"POST", method) + length + b"65536\r\n\r\n" + limit, limit)
          for method in (b"PUT", b"DELETE", b"PATCH", b"OPTIONS")]
prefix = post + b"x-tag:\r\nOther: ignored\r\nX-TAG: \t\r\nX-Tag: a, b \t\r\nX-Pad: "
suffix = b"\r\n" + length + b"65536\r\n\r\n"
boundary = prefix + b"x" * (8192 - len(prefix + suffix)) + suffix
disconnect = (full + b"x", None)
echo = (full + limit, limit)
cases += [(boundary + limit, limit), disconnect, echo,
          (b"HEAD / HTTP/1.1\r\nHost: a\r\n\r\n", b"")]


def exercise(work, measure=False, skip=0):
    path.write_text(program.replace("2, 10,", f"2, {len(work)},"))
    c.write_bytes(subprocess.check_output([compiler, "emit-c", path]))
    flags = ["-O2"] if measure else ["-fsanitize=address,undefined", "-fno-sanitize-recover=all"]
    subprocess.run(["cc", "-std=c17", *flags, c, "-o", exe], check=True)
    p = subprocess.Popen([exe], stdout=subprocess.PIPE)
    try:
        addr = ("127.0.0.1", int(p.stdout.readline()))
        expected = b""
        count = 0
        for index, (request, body) in enumerate(work):
            if index == skip:
                start = time.monotonic()
            with socket.create_connection(addr, 5) as sock:
                sock.sendall(request)
                sock.shutdown(socket.SHUT_WR)
                with sock.makefile("rb") as stream:
                    reply = stream.read()
            if body is None:
                assert not reply, reply[:250]
                continue
            method = request.split(b" ", 1)[0]
            expected += b"/\nX-Method\n" + method + b"\n"
            expected += b"id\nX-TaG\n"
            if method == b"HEAD":
                expected += b"0\n"
            elif request.startswith(prefix):
                expected += b"4\n[test]\n[]\n[]\n[a, b]\n"
            else:
                expected += b"1\n[test]\n"
            count += 1
            headers, data = reply.split(b"\r\n\r\n", 1)
            assert headers.startswith(b"HTTP/1.1 201 "), headers
            assert b"X-Method: " + method in headers.split(b"\r\n"), headers
            assert b"X-Value: test" in headers or method == b"HEAD", headers
            assert b"Injected" not in headers and headers.count(b"Content-Length:") == 1
            assert b"Content-Length: " + (b"65536" if body else b"6") in headers.split(b"\r\n")
            assert data == body
        elapsed = time.monotonic() - start
        _, status, usage = os.wait4(p.pid, 0)
        p.returncode = os.waitstatus_to_exitcode(status)
        assert p.returncode == 0 and p.stdout.read() == expected + f"{count}\n".encode()
        if measure:
            print(len(work), count, round((len(work) - skip) / elapsed), "exchanges/s", usage.ru_maxrss, "peak RSS")
    finally:
        p.kill()
        p.wait()


with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "main.arn"
    c, exe = path.with_suffix(".c"), path.with_suffix("")
    for call, diagnostic in [('ioHttpBody("x")', "E010"), ('ioHttpStatus(1)', "E021"),
                             ('ioHttpHeaderValues(1)', "E021"), ('ioHttpHeaderValues(1, 2)', "E010"),
                             ('ioHttpHeaderValues("id", "X")', "E010"),
                             ('ioHttpHeader(1, 2)', "E010"), ('ioHttpAddHeader(1, "a", 1)', "E010")]:
        path.write_text("IT'S SHOWTIME\n    STAY HERE _, _ = " + call + "\n")
        result = subprocess.run([compiler, "check", path], capture_output=True)
        assert result.returncode == 1 and diagnostic.encode() in result.stderr, result
    for source, diagnostic in [
        ('LEARN IT WELL F() int\n    STAY HERE _, _ = ioHttpHeaderValues(1, "X")\n'
         "    TAKE IT BACK 0\n\nIT'S SHOWTIME\n    TALK TO THE HAND F()", "E018"),
        ("IT'S SHOWTIME\n    STAY HERE TAGS, _ = ioHttpHeaderValues(1, \"X\")", "E020"),
        ("IT'S SHOWTIME\n    STAY HERE TAGS, ERR = ioHttpHeaderValues(1, \"X\")\n"
         "    TALK TO THE HAND list.length(TAGS)", "E010"),
        ("LEARN IT WELL F() int\n    STAY HERE _, _ = ioHttpStatus(1, 404)\n"
         "    TAKE IT BACK 0\n\nIT'S SHOWTIME\n    TALK TO THE HAND F()", "E018"),
        ("IT'S SHOWTIME\n    STAY HERE DATA, _ = ioHttpBody(1)", "E020"),
        ("IT'S SHOWTIME\n    STAY HERE M, E = ioHttpMethod(1)\n    TALK TO THE HAND M", "E010"),
    ]:
        path.write_text(source + "\n")
        result = subprocess.run([compiler, "check", path], capture_output=True)
        assert result.returncode == 1 and diagnostic.encode() in result.stderr, result
    path.write_text("IT'S SHOWTIME\n    STAY HERE _, ERR = ioHttpHeaderValues(1, \"X\")\n"
                    "    WHAT IF THIS IS A DREAM ERR != NO CHANCE\n"
                    "        TALK TO THE HAND ERR == IoError.Argument\n")
    assert subprocess.check_output([compiler, "run", path]) == b"AFFIRMATIVE\n"
    exercise(cases)
    subprocess.run([compiler, "fmt", path, "--check"], check=True)
    if "--measure" in sys.argv:
        exercise([echo] * 128, True)
        exercise([disconnect] * 512 + [echo] * 128, True, skip=512)

example = Path("examples/network/requests.arn")
subprocess.run([compiler, "fmt", example, "--check"], check=True)
run = subprocess.run([compiler, "run", example], capture_output=True, check=True, timeout=10)
assert run.stdout == Path("tests/output/requests.txt").read_bytes() and not run.stderr, run
