"""Exercise serial recursion through a callback, cached imports and case runners."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()


def run(*args, status=0):
    p = subprocess.run(args, cwd=root, capture_output=True, timeout=20, text=True)
    assert p.returncode == status and not p.stderr, p
    return p.stdout


with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    (root / "LIB").mkdir()
    src = root / "LIB/count.arn"
    src.write_text("""LEARN IT WELL APPLY(F: (int) => int, X: int) int
    TAKE IT BACK F(X)

## Count via a callback.
TURN IT ON LEARN IT WELL COUNT(N: int) int
    WHAT IF THIS IS A DREAM N == 0
        TAKE IT BACK 0
    TAKE IT BACK 1 + APPLY(COUNT, N - 1)
""")
    main = root / "main.arn"
    main.write_text("""I HAVE DETAILED FILES LIB

COME OVER AND FIND OUT "deep"
    NO FEAR LIB.COUNT(10000000) == 10000000

COME OVER AND FIND OUT "small"
    NO FEAR LIB.COUNT(4) == 4

LET'S KICK SOME ICE "deep"
    TAKE IT BACK LIB.COUNT(10000000)

IT'S SHOWTIME
    TALK TO THE HAND LIB.COUNT(4)
    TALK TO THE HAND LIB.COUNT(10000000)
""")
    run(compiler, "fmt", "main.arn", "--check")
    sites = {(1, 15): "APPLY", (5, 26): "COUNT"}
    for name in ("count.arn", 'new"%s.arn'):
        src = src.rename(src.with_name(name))
        run(compiler, "build", "main.arn", "-o", "app", "--cache", "cache", "--jobs", "2")
        p = subprocess.run(["./app"], cwd=root, capture_output=True, timeout=20, text=True)
        assert p.returncode == 1 and p.stdout == "4\n", p
        assert p.stderr in {f"./LIB/{name}:{l}:{c}: stack exhausted\n" for l, c in sites}, p

    report = json.loads(run(compiler, "test", "main.arn", "--json", status=1))
    deep, small = report["tests"]
    assert small["passed"] and not deep["passed"], report
    assert deep["message"] == "trap: stack exhausted", deep
    token = sites[deep["line"], deep["column"]]
    assert src.read_text()[deep["start"]:deep["end"]] == token, deep
    assert "trap: stack exhausted" in run(compiler, "bench", "main.arn", status=1)

    # A repeated frame can exceed the entire fixed reporting reserve. Inflate
    # the generated frame independently of record layout and host optimization.
    main.write_text("""LEARN IT WELL COUNT(N: int) int
    WHAT IF THIS IS A DREAM N == 0
        TAKE IT BACK 0
    TAKE IT BACK 1 + COUNT(N - 1)

IT'S SHOWTIME
    TALK TO THE HAND COUNT(2)
    TALK TO THE HAND COUNT(2000000)
""")
    code = run(compiler, "emit-c", "main.arn")
    assert code.count("restart: ;") == 1
    pad = "volatile unsigned char pad[600 * 1024]; pad[0] = 0;"
    (root / "main.c").write_text(code.replace("restart: ;", "restart: ; " + pad))
    run("cc", "-std=c17", "-O0", "main.c", "-o", "app")
    p = subprocess.run(["./app"], cwd=root, capture_output=True, timeout=20, text=True)
    assert (p.returncode, p.stdout, p.stderr) == (1, "2\n", "line 1: stack exhausted\n"), p
