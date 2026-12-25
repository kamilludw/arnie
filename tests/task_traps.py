"""Stress competing native diagnostics and the private test failure channel."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()


def run(*args, status=0, trace=False):
    p = subprocess.run(args, cwd=root, capture_output=True, timeout=20,
                       env=dict(os.environ, ARNIE_TASK_TRACE="1" if trace else "0"))
    assert p.returncode == status, (args, p.returncode, p.stdout[:120], p.stderr[:120])
    return p


def check_json(expected, trace=False):
    p = run(compiler, "test", "main.arn", "--json", status=1, trace=trace)
    assert not p.stderr, p.stderr[:120]
    report = json.loads(p.stdout)
    bad, good = report["tests"]
    assert report["failed"] == report["passed"] == 1 and good["passed"]
    assert not bad["passed"] and bad["output"] == ""
    message = bad.pop("message")
    assert message in expected, (len(message), message[:80], message[-80:])
    line, column, token = expected[message]
    start = sum(map(len, path.read_bytes().splitlines(True)[:line-1])) + column-1
    assert bad == dict(name="race", passed=False, output="", line=line, column=column,
                       start=start, end=start+len(token)), bad
    assert path.read_bytes()[start:bad["end"]] == token


later = """
COME OVER AND FIND OUT "later"
    NO FEAR AFFIRMATIVE
"""
workers = r'''WHAT THE HELL ARE YOU RESULT
    OK(int)

LEARN IT WELL WORK(S: string) RESULT
    WHAT IF THIS IS A DREAM S == ""
        trap("empty\0end")
    trap(S)

'''
body = '''    LIQUID METAL S = "x"
    REPEAT string.length(S) < 131072
        S = string.concat(S, S)
    STAY HERE _ = task.workers([S, "", S, "", S, "", S, ""], 8, WORK)
'''
mixed = '''LEARN IT WELL DEPTH(N: int) int
    WHAT IF THIS IS A DREAM N == 0
        TAKE IT BACK 0
    TAKE IT BACK 1 + DEPTH(N - 1)

LEARN IT WELL FAIL(N: int) int
    WHAT IF THIS IS A DREAM N == 0
        TAKE IT BACK 1 / N
    WHAT IF THIS IS A DREAM N == 1
        TAKE IT BACK bytes.at(bytes.encode("x"), N)
    WHAT IF THIS IS A DREAM N == 2
        STAY HERE XS = [0]
        TAKE IT BACK XS[N]
    trap("lost")

'''
with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    path = root / "main.arn"
    path.write_text(workers + "IT'S SHOWTIME\n" + body +
                    '\nCOME OVER AND FIND OUT "race"\n' + body + later)
    run(compiler, "fmt", "main.arn", "--check")
    run(compiler, "build", "main.arn", "-o", "app")
    messages = {"trap: empty\0end": (6, 9, b"trap"), "trap: " + "x"*131072: (7, 5, b"trap")}
    outputs = [f"main.arn:{line}:{col}: {msg}\n".encode()
               for msg, (line, col, _) in messages.items()]
    for _ in range(24):
        p = run("./app", status=1)
        assert not p.stdout and p.stderr in outputs, (len(p.stderr), p.stderr[:80], p.stderr[-80:])
    for _ in range(6):
        check_json(messages)
    check_json(messages, trace=True)
    p = run(compiler, "test", "main.arn", "--deterministic", status=1)
    assert not p.stderr and p.stdout == (b"FAIL race\n" + outputs[1] +
                                         b"PASS later\n1 passed, 1 failed\n")
    (root / "main.c").write_bytes(run(compiler, "emit-c", "main.arn").stdout)
    run("cc", "-std=c17", "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
        "main.c", "-o", "checked")
    p = run("./checked", status=1)
    assert not p.stdout and p.stderr in outputs, p.stderr[:80]

    path.write_text(workers + 'LET\'S KICK SOME ICE "race"\n' + body + "    TAKE IT BACK 0\n")
    p = run(compiler, "bench", "main.arn", status=1, trace=True)
    assert not p.stderr and p.stdout in [b"FAIL race\n" + out + b"0 passed, 1 failed\n"
                                         for out in outputs], p.stdout[:80]

    # Rotate launch order so every failure has a chance to win.
    calls = ["FAIL(0)", "FAIL(1)", "FAIL(2)", "FAIL(3)", "DEPTH(2000000)"]
    sites = {"division by zero": (8, 22, b"1 / N"),
             "byte range out of bounds": (10, 22, b'bytes.at(bytes.encode("x"), N)'),
             "list range out of bounds": (13, 22, b"XS[N]"),
             "trap: lost": (14, 5, b"trap"),
             "trap: task stack exhausted": (1, 15, b"DEPTH")}
    for reason, (line, col, _) in sites.items():
        suite = "    HE HAD TO SPLIT\n" + "".join(f"        STAY HERE _ = {c}\n" for c in calls)
        path.write_text(mixed + "IT'S SHOWTIME\n" + suite +
                        '\nCOME OVER AND FIND OUT "race"\n' + suite + later)
        run(compiler, "build", "main.arn", "-o", "app")
        for _ in range(8):
            p = run("./app", status=1)
            assert not p.stdout and p.stderr in (
                b"line 8: division by zero\n", b"line 10: byte range out of bounds\n",
                b"line 13: list range out of bounds\n", b"main.arn:14:5: trap: lost\n",
                b"line 1: task stack exhausted\n"), p
        check_json(sites)
        p = run(compiler, "test", "main.arn", "--deterministic", status=1)
        expected = (f"FAIL race\nmain.arn:{line}:{col}: {reason}\n"
                    "PASS later\n1 passed, 1 failed\n")
        assert p.stdout == expected.encode() and not p.stderr, p
        calls.append(calls.pop(0))
