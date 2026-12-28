"""Exercise cleanup, task propagation and module caching in live handlers."""
from pathlib import Path
import socket
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
source = r'''I HAVE DETAILED FILES LIB

WHAT THE HELL ARE YOU RESULT
    OK(int)

LEARN IT WELL STRIPE(N: int) RESULT
    TAKE IT BACK RESULT.OK(LIB.READ(N))

LEARN IT WELL WORK(N: int) int
    TAKE IT BACK LIB.READ(N)

LEARN IT WELL ORDER_KEY(N: int) string
    TAKE IT BACK "key {LIB.READ(N)}"

DO IT LEARN IT WELL REPLY(PATH: string, ID: int) bytes
    WHAT IF THIS IS A DREAM PATH == "/ok"
        STAY HERE _, OLD = ioHttpCancelled(ID - 1)
        WHAT IF THIS IS A DREAM OLD == NO CHANCE
            trap("stale request")
        TAKE IT BACK bytes.encode("ok")
    ioStatus(91)
    STAY HERE Q = task.queue([1, 2, 3, 4], 1)
    STAY HERE _ = task.receive(Q)
    STAY HERE _, _ = ioHttpStatus(ID, 201)
    STAY HERE _, _ = ioHttpAddHeader(ID, "X-Secret", PATH)
    STAY HERE _, _ = ioHttpStop(ID)
    STAY HERE F, OPEN = ioWriter("written")
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK bytes.encode("open failed")
    WHAT IF THIS IS A DREAM ioWriteChunk(F, bytes.encode(PATH)) != NO CHANCE
        TAKE IT BACK bytes.encode("write failed")
    WHAT IF THIS IS A DREAM PATH == "/exit"
        HASTA LA VISTA, BABY 17
    WHAT IF THIS IS A DREAM PATH == "/workers"
        STAY HERE _ = task.workers([1, 0], 2, STRIPE)
        TALK TO THE HAND "continued after worker failure"
    WHAT IF THIS IS A DREAM PATH == "/task"
        HE HAD TO SPLIT
            STAY HERE A = WORK(1)
            STAY HERE B = WORK(0)
        TAKE IT BACK bytes.encode("{A}{B}")
    WHAT IF THIS IS A DREAM PATH == "/import"
        STAY HERE _ = ["prefix {PATH}", "value {LIB.READ(1)}"]
    WHAT IF THIS IS A DREAM PATH == "/map"
        STAY HERE _ = [0, 1].map(WORK)
    WHAT IF THIS IS A DREAM PATH == "/sort"
        STAY HERE _ = [0, 0, 1].sortby(ORDER_KEY)
        TALK TO THE HAND "continued after key failure"
    WHAT IF THIS IS A DREAM PATH == "/slice"
        STAY HERE _ = bytes.slice(bytes.encode(PATH), 0, 7)
    WHAT IF THIS IS A DREAM PATH == "/negative"
        STAY HERE _ = list.fill(-1, string.concat(PATH, "!"))
        TALK TO THE HAND "continued after negative length"
    WHAT IF THIS IS A DREAM PATH == "/large"
        STAY HERE _ = list.fill(9223372036854775807, string.concat(PATH, "!"))
        TALK TO THE HAND "continued after oversized length"
    WHAT IF THIS IS A DREAM PATH == "/shift"
        STAY HERE _ = int.shiftLeft(1, string.length(PATH) + 58)
        TALK TO THE HAND "continued after invalid shift"
    trap("private {PATH}")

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
    STAY HERE N, ERR = ioHttpServeLimited(S, 1, 10, 5000, 0, 2, REPLY)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK -4
    TAKE IT BACK N

IT'S SHOWTIME
    TALK TO THE HAND SERVE()
'''
helper = '''## Read a single element.
TURN IT ON LEARN IT WELL READ(N: int) int
    STAY HERE VALUES = [42]
    TAKE IT BACK VALUES[N]
'''
failure = b"HTTP/1.1 500 Internal Server Error\r\nConnection: close\r\nContent-Length: 0\r\n\r\n"
success = b"HTTP/1.1 200 OK\r\nConnection: close\r\nContent-Length: 2\r\n\r\nok"


def exercise(paths, status, stats):
    with subprocess.Popen(["./server"], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as p:
        try:
            port = int(p.stdout.readline())
            for path in paths:
                with socket.create_connection(("127.0.0.1", port), 6) as s:
                    s.sendall(f"GET /{path} HTTP/1.1\r\nHost: a\r\n\r\n".encode())
                    with s.makefile("rb") as stream:
                        reply = stream.read()
                expected = {"ok": success, "exit": b""}.get(path, failure)
                assert reply == expected, (path, reply)
                if path != "ok":
                    assert (root / "written").read_text() == "/" + path
            out, err = p.communicate(timeout=6)
            assert p.returncode == status and out == (b"" if status else b"1\n"), (out, err)
            if stats:
                assert b" live=0 live_bytes=0 " in err and err.count(b"\n") == 1, err
            else:
                assert not err, err
        finally:
            if p.poll() is None:
                p.kill()


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root / "LIB").mkdir()
    (root / "LIB/read.arn").write_text(helper)
    main = root / "main.arn"
    main.write_text(source)
    subprocess.run([compiler, "check", main], check=True)
    subprocess.run([compiler, "fmt", main, "--check"], check=True)
    with (root / "server.c").open("wb") as c:
        subprocess.run([compiler, "emit-c", main], stdout=c, check=True)
    # No later task body may start after a trapped inline sibling.
    generated = root / "server.c"
    code = generated.read_text()
    assert "restart: ;" in code
    generated.write_text(code.replace("restart: ;", "restart: if(handlerFailed)abort();"))
    subprocess.run(["cc", "-std=c17", "-DARNIE_ARC_STATS", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", "server.c", "-o", "server"], cwd=root, check=True)
    paths = ["trap", "task", "import", "map", "sort", "slice", "workers", "negative", "large", "ok"]
    exercise(["exit"], 17, True)
    exercise(paths, 0, True)
    exercise(["shift"] * 9 + ["ok"], 0, True)
    # Change only the live call and entry body. Keep declarations and source
    # offsets identical so the listener feature must invalidate LIB.
    serve = "ioHttpServeLimited(S, 1, 10, 5000, 0, 2, REPLY)"
    plain = source.replace(serve, "ioHttpCancelled(S)".ljust(len(serve)))
    plain = plain.replace("TALK TO THE HAND SERVE()", "TALK TO THE HAND WORK(0)")
    assert len(plain) == len(source)
    for program in (plain, source):
        main.write_text(program)
        if program == source:
            report = subprocess.check_output([compiler, "explain", main, "--cache", "cache"], cwd=root)
            assert report == b"miss root\nmiss LIB\n", report
        subprocess.run([compiler, "build", main, "-o", "server", "--cache", "cache",
                        "--jobs", "2"], cwd=root, check=True)
        if program == plain:
            assert subprocess.check_output(["./server"], cwd=root) == b"42\n"
    exercise(paths, 0, False)

    # A recorder in the same translation unit still reports ordinary traps.
    main.write_text(source.split("IT'S SHOWTIME")[0] + r'''IT'S SHOWTIME
    STAY HERE REQUEST = bytes.encode("GET /trap HTTP/1.1\r\nHost: a\r\n\r\n")
    STAY HERE _, _ = ioHttpTest(REQUEST, NEGATIVE, REPLY)
''')
    p = subprocess.run([compiler, "run", "main.arn"], cwd=root, capture_output=True, timeout=15)
    assert p.returncode == 1 and not p.stdout, p
    assert p.stderr.endswith(b":5: trap: private /trap\n"), p
