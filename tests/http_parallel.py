"""Force overlapping requests with peer half-closes as barriers."""
from contextlib import contextmanager
from pathlib import Path
import select
import socket
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
source = r'''DO IT LEARN IT WELL WAIT_FOR_CLOSE(ID: int) int
    STAY HERE DONE, ERR = ioHttpCancelled(ID)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        trap("lost request")
    WHAT IF THIS IS A DREAM DONE == 1
        TAKE IT BACK ID
    TAKE IT BACK WAIT_FOR_CLOSE(ID)

DO IT LEARN IT WELL REPLY(PATH: string, ID: int) bytes
    ioStatus(88)
    STAY HERE _, WRONG = ioHttpStop(ID - 1)
    WHAT IF THIS IS A DREAM WRONG == NO CHANCE
        trap("missing error")
    WHAT IF THIS IS A DREAM WRONG != IoError.Argument
        trap("foreign request")
    STAY HERE _, CLOSE = ioTcpPort(1)
    WHAT IF THIS IS A DREAM CLOSE == NO CHANCE
        trap("missing error")
    WHAT IF THIS IS A DREAM CLOSE != IoError.Argument
        trap("listener leaked")
    STAY HERE _, _ = ioHttpAddHeader(ID, "X-Path", PATH)
    WHAT IF THIS IS A DREAM PATH == "/exit"
        HASTA LA VISTA, BABY 17
    WHAT IF THIS IS A DREAM PATH == "/bad"
        STAY HERE _, _ = ioHttpStop(ID)
        trap("discard stop")
    WHAT IF THIS IS A DREAM PATH == "/stop"
        STAY HERE _, _ = ioHttpStop(ID)
    WHAT IF THIS IS A DREAM PATH == "/wait"
        STAY HERE F, OPEN = ioWriter("stream{ID}")
        WHAT IF THIS IS A DREAM OPEN != NO CHANCE
            trap("open")
        STAY HERE _ = ioStdout(bytes.encode("ready {ID} {F}\n"))
        STAY HERE N = WAIT_FOR_CLOSE(ID)
        WHAT IF THIS IS A DREAM ioWriteChunk(F, bytes.encode("{N}")) != NO CHANCE
            trap("write")
        TAKE IT BACK bytes.encode("{N}")
    TAKE IT BACK bytes.encode(PATH)

DO IT LEARN IT WELL ARG(N: int) int
    STAY HERE _ = ioStdout(bytes.encode("{N}\n"))
    TAKE IT BACK N

DO IT LEARN IT WELL SERVE() int
    STAY HERE S, OPEN = ioTcpListen(0)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK -1
    STAY HERE PORT, QUERY = ioTcpPort(S)
    WHAT IF THIS IS A DREAM QUERY != NO CHANCE
        TAKE IT BACK -2
    STAY HERE _, ZERO = ioHttpServeParallel(S, 0, 1, 10, REPLY)
    WHAT IF THIS IS A DREAM ZERO == NO CHANCE
        TAKE IT BACK -3
    STAY HERE _, BIG = ioHttpServeParallel(S, 33, 1, 10, REPLY)
    WHAT IF THIS IS A DREAM BIG == NO CHANCE
        TAKE IT BACK -3
    WHAT IF THIS IS A DREAM ZERO != IoError.Argument || BIG != IoError.Argument
        TAKE IT BACK -3
    STAY HERE _ = ioStdout(bytes.encode("{PORT}\n"))
    STAY HERE N, ERR = ioHttpServeParallel(S, ARG(2), ARG(8), ARG(15000), REPLY)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK -4
    STAY HERE CHECKED, ISSUE = ioTcpPort(S)
    WHAT IF THIS IS A DREAM ISSUE != NO CHANCE
        TAKE IT BACK -5
    WHAT IF THIS IS A DREAM CHECKED != PORT
        TAKE IT BACK -6
    TAKE IT BACK N

IT'S SHOWTIME
    TALK TO THE HAND SERVE()
'''
failure = b"HTTP/1.1 500 Internal Server Error\r\nConnection: close\r\nContent-Length: 0\r\n\r\n"


def expect(sock, path, body):
    with sock.makefile("rb") as s:
        reply = s.read()
    if body is None:
        assert reply == failure, reply
    else:
        expected = b"HTTP/1.1 200 OK\r\nConnection: close\r\nContent-Length: %d\r\nX-Path: %s\r\n\r\n"
        assert reply == expected % (len(body), path) + body, reply


def exercise(exiting, stats):
    with subprocess.Popen(["./server"], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          bufsize=0) as p:
        try:
            def line():
                assert select.select([p.stdout], [], [], 5)[0], "missing barrier"
                return p.stdout.readline()

            @contextmanager
            def request(path):
                with socket.create_connection(("127.0.0.1", port), 5) as s:
                    s.sendall(b"GET " + path + b" HTTP/1.1\r\nHost: a\r\n\r\n")
                    yield s

            port = int(line())
            assert [line() for _ in range(3)] == [b"2\n", b"8\n", b"15000\n"]
            if exiting:
                with request(b"/exit") as s:
                    assert s.recv(64) == b""
            else:
                with request(b"/wait") as a, request(b"/wait") as b:
                    first, second = line().split(), line().split()
                    assert first[0] == second[0] == b"ready"
                    ids = first[1:] + second[1:]
                    assert len(set(ids)) == 4
                    # Both slots are held. A queued request must wait for a release.
                    with request(b"/bad") as queued:
                        assert not select.select([queued], [], [], 0.1)[0]
                        b.shutdown(socket.SHUT_WR)
                        requests = sorted([first[1], second[1]], key=int)
                        expect(b, b"/wait", requests[1])
                        expect(queued, b"/bad", None)
                    with request(b"/stop") as stop:
                        expect(stop, b"/stop", b"/stop")
                    a.shutdown(socket.SHUT_WR)
                    expect(a, b"/wait", requests[0])
                    for n in requests:
                        assert (root / ("stream" + n.decode())).read_bytes() == n
            out, err = p.communicate(timeout=5)
            assert (p.returncode, out) == ((17, b"") if exiting else (0, b"3\n")), (p.returncode, out, err)
            assert (b" live=0 live_bytes=0 " in err and err.count(b"\n") == 1) if stats else not err, err
        finally:
            if p.poll() is None:
                p.kill()


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    path = root / "main.arn"
    path.write_text(source)
    subprocess.run([compiler, "check", path], check=True)
    subprocess.run([compiler, "fmt", path, "--check"], check=True)
    subprocess.run([compiler, "build", path, "-o", root / "server"], check=True)
    exercise(False, False)
    exercise(True, False)
    code = subprocess.check_output([compiler, "emit-c", path])
    subprocess.run(["cc", "-std=c17", "-DARNIE_ARC_STATS", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", "-x", "c", "-", "-o", root / "server"], input=code, check=True)
    exercise(False, True)
    exercise(True, True)
    call = "ioHttpServeParallel(1, 2, 3, 4, REPLY)"
    for expr, diagnostic in [(call.replace("REPLY", "0"), "E010"), (call.replace(", REPLY", ""), "E021"),
                       (call, "E020"), (call, "E018")]:
        statement = ("N" if diagnostic == "E020" else "_") + ", _ = " + expr
        path.write_text(source.split("IT'S SHOWTIME")[0] + (
            "LEARN IT WELL PURE() int\n    STAY HERE " + statement + "\n    TAKE IT BACK 0\n\nIT'S SHOWTIME\n    TALK TO THE HAND PURE()\n"
            if diagnostic == "E018" else "IT'S SHOWTIME\n    STAY HERE " + statement + "\n"))
        p = subprocess.run([compiler, "check", path], capture_output=True, text=True)
        assert p.returncode == 1 and diagnostic in p.stderr, p

    # Concurrent callbacks borrow one immutable list until every worker joins.
    captured = source.replace("DO IT LEARN IT WELL SERVE()", '''DO IT LEARN IT WELL COPY(PATH: string, ID: int, ITEMS: [string]) bytes
    STAY HERE UPDATED = list.put(ITEMS, 0, PATH)
    TAKE IT BACK REPLY(UPDATED[0], ID)

DO IT LEARN IT WELL SERVE()''')
    captured = captured.replace("    STAY HERE N, ERR = ioHttpServeParallel",
                                '    STAY HERE ITEMS = ["port {PORT}"]\n    STAY HERE N, ERR = ioHttpServeParallel')
    captured = captured.replace("ARG(15000), REPLY)", "ARG(15000), DO IT(P: string, I: int) bytes => COPY(P, I, ITEMS))")
    captured = captured.replace("    TAKE IT BACK N\n\nIT'S SHOWTIME", '''    WHAT IF THIS IS A DREAM ITEMS[0] != "port {PORT}"
        TAKE IT BACK -7
    TAKE IT BACK N

IT'S SHOWTIME''')
    path.write_text(captured)
    closure = subprocess.check_output([compiler, "emit-c", path])
    subprocess.run(["cc", "-std=c17", "-DARNIE_ARC_STATS", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", "-x", "c", "-", "-o", root / "server"], input=closure, check=True)
    exercise(False, True)
    exercise(True, True)
    path.write_text(captured.replace("STAY HERE ITEMS =", "LIQUID METAL ITEMS ="))
    p = subprocess.run([compiler, "check", path], capture_output=True)
    assert p.returncode == 1 and b"cannot capture a mutable local" in p.stderr, p

    # Optional runtime counters are shared even when user streams are private.
    path.write_text(source.replace("    ioStatus(88)", '''    STAY HERE _ = [ID]
    STAY HERE _ = {"id": ID}
    STAY HERE _ = bytes.search(bytes.encode(PATH), bytes.encode("/"))
    STAY HERE H = task.deadline(9223372036854775807)
    STAY HERE _ = task.wait(H, 1)
    ioStatus(88)'''))
    measured = subprocess.check_output([compiler, "emit-c", path])
    for counter in ["growths", "probes", "max_probe", "list_capacity_changes", "list_copied_bytes",
                    "match_steps", "match_bytes", "testMillis"]:
        measured += f"\nvoid probe_{counter}(void) {{ atomic_load(&{counter}); }}\n".encode()
    subprocess.run(["cc", "-std=c17", "-DARNIE_LIST_STATS", "-DARNIE_MAP_STATS",
                    "-DARNIE_MATCH_STATS", "-DARNIE_DETERMINISTIC", "-fsyntax-only", "-x", "c", "-"],
                   input=measured, check=True)

    # Exercise the last serial and a worker whose budget expired before scheduling.
    probe = b"#define main generatedMain\n" + code + br"""
#undef main
#include <assert.h>
static int calls;
static String *observe(String *path, int64_t id) {
    ++calls;
    return &ioEmpty;
}
int main(void) {
    HttpHandler handler = {.plain=observe};
    ioSerial = INT64_MAX-1;
    assert(ioNewId()==INT64_MAX && !ioNewId() && ioSerial==INT64_MAX);
    String req = {.bytes="GET / HTTP/1.1\r\nHost: a\r\n\r\n"};
    req.length = strlen(req.bytes);
    assert(ioHttpTest(&req,0,handler).r1.present && !calls);
    int ready[2];
    assert(!pipe(ready));
    Exchange expired = {.fd=1,.id=2,.end=0,.target="/",.data="GET"};
    ServerWorker w = {.slot=&expired,.notify=ready[1],.handler=handler};
    serverWork(&w);
    assert(w.result==-1 && !calls);
    close(ready[0]);
    close(ready[1]);
}
"""
    subprocess.run(["cc", "-std=c17", "-x", "c", "-", "-o", root / "probe"], input=probe, check=True)
    subprocess.run(["./probe"], cwd=root, check=True)
