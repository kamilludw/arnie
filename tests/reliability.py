"""Sample idle service and editor processes between equal batches of work."""
from http.client import HTTPConnection
import json
from pathlib import Path
import select
from statistics import median
import subprocess
import sys
import tempfile
from time import perf_counter_ns

compiler = Path(sys.argv[1]).resolve()
example = Path("examples/network/reliability.arn").read_text()
measure = "--measure" in sys.argv
windows = 100 if measure else 3
requests = 500 if measure else 4
edits = 50 if measure else 2


def sample(p):
    assert p.poll() is None, p.returncode
    pid = str(p.pid)
    files = subprocess.check_output(["lsof", "-nP", "-p", pid, "-Ff"], timeout=10)
    handles = sum(line[1:].isdigit() for line in files.splitlines() if line.startswith(b"f"))
    rss = int(subprocess.check_output(["ps", "-o", "rss=", "-p", pid], timeout=10))
    assert handles >= 3 and rss > 0, (handles, rss)
    return handles, rss


def exercise(name, p, operation, count):
    samples = []
    for window in range(windows + 1):
        times = []
        errors = 0
        for i in range(count):
            begin = perf_counter_ns()
            errors += operation(window * count + i)
            times.append(perf_counter_ns() - begin)
        if window:
            handles, rss = sample(p)
            samples.append(dict(fds=handles, rss_kib=rss, expected_errors=errors,
                                median_ns=median(times)))
    first, last = samples[0], samples[-1]
    print(json.dumps(dict(workload=name, per_window=count, samples=samples,
                          drift=last["median_ns"] / first["median_ns"] - 1)), flush=True)
    assert all(s["fds"] == first["fds"] for s in samples), samples
    # Require sustained growth beyond allocator noise at two consecutive checkpoints.
    ceiling = first["rss_kib"] + max(4096, first["rss_kib"] * .15)
    assert min(s["rss_kib"] for s in samples[-2:]) <= ceiling, samples


def line(p):
    assert select.select([p.stdout], [], [], 30)[0], "no reply"
    data = p.stdout.readline()
    assert data, p.poll()
    return data


def service(p):
    port = int(line(p))

    def request(i):
        busy = i % 2
        conn = HTTPConnection("127.0.0.1", port, timeout=10)
        try:
            conn.request("GET", "/busy" if busy else "/ok")
            response = conn.getresponse()
            assert response.status == (503 if busy else 200)
            assert response.read() == b"42"
        finally:
            conn.close()
        return busy

    exercise("http + split/join", p, request, requests)
    request(0)
    assert int(line(p)) == (windows + 1) * requests + 1


def editor(p):
    def send(method, id=None, **params):
        message = dict(jsonrpc="2.0", method=method, params=params)
        if id is not None:
            message["id"] = id
        body = json.dumps(message).encode()
        p.stdin.write(b"Content-Length: %d\r\n\r\n" % len(body) + body)
        p.stdin.flush()
        if method in ("initialized", "exit"):
            return
        size = int(line(p).split(b":")[1])
        assert line(p) == b"\r\n"
        reply = json.loads(p.stdout.read(size))
        if id is not None:
            assert reply["id"] == id and "result" in reply
        return reply

    send("initialize", 1)
    send("initialized")
    uri = "untitled:reliability"
    assert not send("textDocument/didOpen", textDocument=dict(
        uri=uri, version=0, text=example))["params"]["diagnostics"]

    def change(i):
        bad = not i % 2
        text = example.replace("STEP(19)", "STEP(AFFIRMATIVE)") if bad else example
        result = send("textDocument/didChange", textDocument=dict(uri=uri, version=i+1),
                      contentChanges=[dict(text=text)])
        assert result["method"] == "textDocument/publishDiagnostics"
        params = result["params"]
        assert params["uri"] == uri and params["version"] == i + 1
        assert [d["code"] for d in params["diagnostics"]] == (["E010"] if bad else [])
        return bad

    exercise("lsp + compiler", p, change, edits)
    assert send("textDocument/didClose", textDocument=dict(uri=uri))["params"]["diagnostics"] == []
    send("shutdown", 2)
    send("exit")


def run(command, workload):
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, bufsize=0) as p:
        try:
            workload(p)
            out, err = p.communicate(timeout=30)
            assert (p.returncode, out, err) == (0, b"", b""), (p.returncode, out, err)
        finally:
            p.kill()


with tempfile.TemporaryDirectory() as tmp:
    src, exe = Path(tmp, "main.arn"), Path(tmp, "app")
    src.write_text(example.split("IT'S SHOWTIME")[0] + f"""IT'S SHOWTIME
    STAY HERE S, OPEN = ioTcpListen(0)
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE PORT, QUERY = ioTcpPort(S)
        WHAT IF THIS IS A DREAM QUERY == NO CHANCE
            STAY HERE WRITE = ioStdout(bytes.encode("{{PORT}}\\n"))
            WHAT IF THIS IS A DREAM WRITE == NO CHANCE
                STAY HERE N, ERR = ioHttpServe(S, 1, {(windows+1)*requests+1}, 5000, REPLY)
                WHAT IF THIS IS A DREAM ERR == NO CHANCE
                    TALK TO THE HAND N
        WHAT IF THIS IS A DREAM ioClose(S) != NO CHANCE
            ioStatus(1)
""")
    subprocess.run([compiler, "build", src, "-o", exe], check=True, timeout=30)
    run([exe], service)
    run([compiler, "lsp"], editor)
