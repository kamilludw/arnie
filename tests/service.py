"""Exercise two service processes in an empty directory, reporting raw samples."""
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import select
import sqlite3
import subprocess
import sys
import time


def log(stream, event):
    assert select.select([stream], [], [], 6)[0], event
    line = json.loads(stream.readline())
    assert line["message"] == event, line
    assert line["level"] == ("error" if event == "unavailable" else "info")
    return line["fields"]


def lifecycle(previous):
    p = subprocess.Popen(["./service", "settings.toml"], stdout=subprocess.PIPE, bufsize=0)
    samples = []
    try:
        port = log(p.stdout, "ready")["port"]

        def request(path, status, body):
            start = time.perf_counter_ns()
            conn = HTTPConnection("127.0.0.1", port, timeout=5)
            try:
                conn.request("GET", path)
                response = conn.getresponse()
                assert (response.status, response.read()) == (status, body)
            finally:
                conn.close()
            return time.perf_counter_ns() - start

        for _ in range(32):
            samples.append(request("/visit", 200, b"recorded"))
        with sqlite3.connect("visits.db") as db:
            db.execute("begin immediate")
            assert db.execute("select count(*) from visits").fetchone() == (previous + 32,)
            request("/visit", 503, b"unavailable")
            assert log(p.stdout, "unavailable")["request"] > 0
        samples.append(request("/visit", 200, b"recorded"))
        request("/stop", 200, b"stopping")
        assert log(p.stdout, "stopped") == {"responses": 35}
        assert select.select([p.stdout], [], [], 6)[0] and p.stdout.readline() == b""
        _, status, stats = os.wait4(p.pid, 0)
        p.returncode = os.waitstatus_to_exitcode(status)
        assert p.returncode == 0
        with db:
            assert db.execute("select count(*) from visits").fetchone() == (previous + 33,)
        db.close()
        rss = stats.ru_maxrss * (1 if sys.platform == "darwin" else 1024)
        assert rss > 0
        return {"visit_ns": samples, "peak_rss_bytes": rss}
    finally:
        p.kill()
        p.wait()
        p.stdout.close()


config = Path("settings.toml")
for slots in (0, 33, '"1"'):
    config.write_text(f"slots = {slots}\nbudget = 5000\n")
    bad = subprocess.run(["./service", config], capture_output=True, timeout=3)
    assert bad.returncode == 1 and not bad.stdout and not Path("visits.db").exists()
config.write_text("slots = 1\nbudget = 5000\n")
print(json.dumps([lifecycle(0), lifecycle(33)]))
