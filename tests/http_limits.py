"""Check independent HTTP limits on the recorder and fragmented socket input."""
from pathlib import Path
import os
import socket
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
handler = r'''DO IT LEARN IT WELL REPLY(PATH: string, ID: int) bytes
    TALK TO THE HAND PATH
    STAY HERE BODY, ERR = ioHttpBody(ID)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK bytes.encode("error")
    WHAT IF THIS IS A DREAM PATH == "/small"
        TAKE IT BACK bytes.encode("x")
    TAKE IT BACK BODY

'''
serve = handler + r'''DO IT LEARN IT WELL RUN() int
    STAY HERE S, OPEN = ioTcpListen(0)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK -1
    STAY HERE _, BAD = ioHttpServeLimited(S, 1, 1, 100, -1, 0, REPLY)
    WHAT IF THIS IS A DREAM BAD == NO CHANCE
        TAKE IT BACK -5
    WHAT IF THIS IS A DREAM BAD != IoError.Argument
        TAKE IT BACK -6
    STAY HERE _, HIGH = ioHttpServeLimited(S, 1, 1, 100, 0, 1048577, REPLY)
    WHAT IF THIS IS A DREAM HIGH == NO CHANCE
        TAKE IT BACK -7
    WHAT IF THIS IS A DREAM HIGH != IoError.Argument
        TAKE IT BACK -8
    STAY HERE PORT, QUERY = ioTcpPort(S)
    WHAT IF THIS IS A DREAM QUERY != NO CHANCE
        TAKE IT BACK -2
    STAY HERE WRITE = ioStdout(bytes.encode("{PORT}\n"))
    WHAT IF THIS IS A DREAM WRITE != NO CHANCE
        TAKE IT BACK -3
    STAY HERE N, ERR = ioHttpServeLimited(S, 1, COUNT, 5000, INPUT, OUTPUT, REPLY)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK -4
    TAKE IT BACK N

IT'S SHOWTIME
    TALK TO THE HAND RUN()
'''
record = handler + r'''DO IT LEARN IT WELL LIMIT(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

IT'S SHOWTIME
    STAY HERE Q = bytes.encode("POST / HTTP/1.1\r\nHost: a\r\nContent-Length: 2\r\n\r\nab")
    STAY HERE R, E = ioHttpTestLimited(Q, NEGATIVE, LIMIT(2), LIMIT(3), REPLY)
    WHAT IF THIS IS A DREAM E == NO CHANCE
        TALK TO THE HAND R == bytes.encode("HTTP/1.1 200 OK\r\nConnection: close\r\nContent-Length: 2\r\n\r\nab")
'''
maximum = 1048576
too_big = b"413 Content Too Large"
failed = b"500 Internal Server Error"
ok = b"200 OK"


def exercise(request, response, cases):
    source = serve.replace("COUNT", str(len(cases))).replace("INPUT", str(request)).replace("OUTPUT", str(response))
    path.write_text(source)
    c.write_bytes(subprocess.check_output([compiler, "emit-c", path]))
    flags = ["-O2"] if "--measure" in sys.argv else ["-fsanitize=address,undefined", "-fno-sanitize-recover=all"]
    subprocess.run(["cc", "-std=c17", *flags, c, "-o", exe], check=True)
    with subprocess.Popen([exe], stdout=subprocess.PIPE) as p:
        addr = ("127.0.0.1", int(p.stdout.readline()))
        trace = b""
        count = 0
        for target, size, status in cases:
            prefix = b"POST " + target + b" HTTP/1.1\r\nHost: a\r\nContent-Length: "
            prefix += str(size).encode() + b"\r\n\r\n"
            body = (bytes(range(256)) * ((size + 255) // 256))[:size]
            with socket.create_connection(addr, 5) as s:
                s.sendall(prefix)
                if status != too_big:
                    trace += target + b"\n"
                    for i in range(0, size, 4093):
                        s.sendall(body[i:i+4093])
                with s.makefile("rb") as stream:
                    reply = stream.read()
            expected = b""
            if status == ok:
                count += 1
                expected = b"x" if target == b"/small" else body
            assert reply == (b"HTTP/1.1 " + status + b"\r\nConnection: close\r\nContent-Length: " +
                             str(len(expected)).encode() + b"\r\n\r\n" + expected), reply[:100]
        _, result, usage = os.wait4(p.pid, 0)
        p.returncode = os.waitstatus_to_exitcode(result)
        assert p.returncode == 0 and p.stdout.read() == trace + str(count).encode() + b"\n"
        if "--measure" in sys.argv:
            print(request, response, "peak RSS bytes", usage.ru_maxrss * (1 if sys.platform == "darwin" else 1024))


with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "main.arn"
    c = path.with_suffix(".c")
    exe = path.with_suffix("")
    exercise(0, 0, [(b"/", 1, too_big), (b"/small", 0, failed), (b"/", 0, ok)])
    exercise(maximum, 1, [(b"/", 2, failed), (b"/small", maximum, ok)])
    exercise(maximum, maximum, [(b"/", maximum + 1, too_big), (b"/", maximum, ok)])
    exercise(65537, 65536, [(b"/", 65538, too_big), (b"/", 65537, failed), (b"/", 65536, ok)])
    for index, (a, b) in enumerate([(1, 2), (-1, 2), (2, -1), (maximum + 1, 2), (2, maximum + 1)]):
        record += f"""    STAY HERE _, ERR{index} = ioHttpTestLimited(Q, NEGATIVE, {a}, {b}, REPLY)
    WHAT IF THIS IS A DREAM ERR{index} != NO CHANCE
        TALK TO THE HAND ERR{index} == IoError.Argument
"""
    path.write_text(record)
    subprocess.run([compiler, "fmt", path, "--check"], check=True)
    p = subprocess.run([compiler, "run", path], check=True, capture_output=True)
    assert p.stdout == b"2\n3\n/\n" + b"AFFIRMATIVE\n" * 6 and not p.stderr, p
    pure = handler + """LEARN IT WELL TEST() int
    STAY HERE _, _ = ioHttpTestLimited(bytes.encode(""), NEGATIVE, 0, 0, REPLY)
    TAKE IT BACK 0

IT'S SHOWTIME
    TALK TO THE HAND TEST()
"""
    for source, code in [
        (pure, "E018"),
        (record.replace("LIMIT(2)", "NEGATIVE"), "E010"),
        (record.replace("LIMIT(3), ", ""), "E021: too few arguments"),
        (record.replace("Q, NEGATIVE, LIMIT(2), LIMIT(3), REPLY", ""), "E021"),
        (record.split("    WHAT IF THIS IS A DREAM E ==")[0].replace("R, E =", "R, _ ="), "E020"),
        (serve.replace("COUNT", "1").replace("INPUT", "0").replace("OUTPUT", "NEGATIVE"), "E010"),
    ]:
        path.write_text(source)
        p = subprocess.run([compiler, "check", path], capture_output=True, text=True)
        assert p.returncode == 1 and code in p.stderr, p
