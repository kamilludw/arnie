"""Measure closed call evaluations, ownership, diagnostics and fallback paths."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def run(*args, code=0, **options):
    p = subprocess.run(args, capture_output=True, timeout=30, **options)
    assert p.returncode == code, p
    return p


def clean(*args, **options):
    p = run(*args, **options)
    assert not p.stderr, p
    return p.stdout


def compile_case(program):
    source.write_text(program)
    source.write_bytes(clean(compiler, "fmt", source, "--stdout"))
    clean(compiler, "fmt", source, "--check")
    c = clean(compiler, "emit-c", source)
    assert c == clean(compiler, "emit-c", source)
    return c


def count(label, program, output, expected, *, threads=False):
    # Count one initial empty collection per body execution, including in
    # concurrent workers. ARC instrumentation forces task execution inline.
    body, n = re.subn(rb"^(List|Map) v\d+ = \{0\};$", rb"++entries; \g<0>",
                      compile_case(program), count=1, flags=re.M)
    assert n == 1, label
    body = b"static _Atomic unsigned entries;\n" + body
    end = b"return 0;\n}\n"
    assert body.endswith(end)
    body = body[:-len(end)] + b'printf("entries=%u\\n",entries);\n' + end
    body = body.replace(b"return arc_report();", b"if (arc_report()) return 1;")
    for threaded in ([True, False] if threads else [False]):
        flags = [] if threaded else ["-DARNIE_ARC_STATS"]
        clean("cc", "-std=c17", "-pthread", "-fsanitize=address,undefined",
              "-fno-sanitize-recover=all", *flags, "-x", "c", "-", "-o", binary, input=body)
        p = run(binary, env=dict(os.environ, ARNIE_TASK_TRACE="1"))
        if not threaded:
            assert b" live=0 live_bytes=0 " in p.stderr, p
        if threads:
            mode = b"thread" if threaded else b"inline"
            assert p.stderr.count(b" call " + mode + b"\n") == 2, p
        lines = p.stdout.decode().splitlines()
        assert lines[:-1] == output, p
        print(label, lines[-1], "expected", expected)
        if lines[-1] != f"entries={expected}":
            failures.append(label)


table = """LEARN IT WELL TABLE() [int]
    LIQUID METAL XS: [int] = []
    REPEAT list.length(XS) < 128
        STAY HERE I = list.length(XS)
        XS = list.append(XS, I * I)
    TAKE IT BACK XS

"""
tasks = """LEARN IT WELL GET(I: int) int
    LIQUID METAL XS = TABLE()
    XS = list.put(XS, 1, I)
    TAKE IT BACK XS[1] + TABLE()[1] + TABLE()[127]

IT'S SHOWTIME
    HE HAD TO SPLIT
        STAY HERE A = GET(2)
        STAY HERE B = GET(3)
    TALK TO THE HAND A
    TALK TO THE HAND B
    TALK TO THE HAND TABLE()[1]
"""
mapping = """LEARN IT WELL PAIRS() {int: int}
    LIQUID METAL M: {int: int} = {}
    REPEAT I in [-9223372036854775808, 9223372036854775807]
        M = map.put(M, I, I)
        WHAT IF THIS IS A DREAM I > 0
            TAKE IT BACK M
    TAKE IT BACK M

IT'S SHOWTIME
    LIQUID METAL A = PAIRS()
    A = map.put(A, 0, 0)
    TALK TO THE HAND map.length(A)
    REPEAT X in PAIRS()
        TALK TO THE HAND X
"""
empty = """LEARN IT WELL EMPTY() [int]
    LIQUID METAL XS: [int] = []
    REPEAT NEGATIVE
        XS = list.append(XS, 1)
    TAKE IT BACK XS

IT'S SHOWTIME
    TALK TO THE HAND list.length(EMPTY())
    TALK TO THE HAND list.length(EMPTY())
"""
guarded = """WHAT THE HELL ARE YOU PROBLEM
    MISSING

LEARN IT WELL FAIL() ([int], PROBLEM?)
    LIQUID METAL XS: [int] = []
    REPEAT I in [1]
        XS = list.append(XS, I)
    TAKE IT BACK XS, PROBLEM.MISSING

IT'S SHOWTIME
    REPEAT I in [1, 2]
        STAY HERE _, ERR = FAIL()
        WHAT IF THIS IS A DREAM ERR != NO CHANCE
            TALK TO THE HAND I
"""
danger = """LEARN IT WELL DANGER() [int]
    LIQUID METAL XS: [int] = []
    REPEAT I in [0]
        XS = list.append(XS, 7 / I)
    TAKE IT BACK XS

IT'S SHOWTIME
    TALK TO THE HAND "before"
    WHAT IF THIS IS A DREAM NEGATIVE
        TALK TO THE HAND DANGER()[0]
"""
recur = """LEARN IT WELL DEEP() [int]
    LIQUID METAL XS: [int] = []
    REPEAT I in [1]
        XS = list.append(XS, I)
    TAKE IT BACK list.concat(XS, DEEP())

IT'S SHOWTIME
    TALK TO THE HAND DEEP()[0]
"""
calls = """IT'S SHOWTIME
    TALK TO THE HAND TABLE()[1]
    TALK TO THE HAND TABLE()[2]
"""
compiler = Path(sys.argv[1]).resolve()
failures = []
with tempfile.TemporaryDirectory() as folder:
    source = Path(folder) / "calls.arn"
    binary = source.with_suffix("")
    count("workers", table + tasks, ["16132", "16133", "1"], 1, threads=True)
    for kind, expr, value in [("int", "XS[127]", "16129"), ("bool", "XS[127] > 1", "AFFIRMATIVE")]:
        scalar = table.replace("TABLE() [int]", "TABLE() " + kind).replace("TAKE IT BACK XS", "TAKE IT BACK " + expr)
        count(kind, scalar + calls.replace("[1]", "").replace("[2]", ""), [value, value], 1)
    count("map", mapping, ["3", str(-2**63), str(2**63 - 1)], 1)
    count("empty", empty, ["0", "0"], 1)
    count("guarded", guarded, ["1", "2"], 2)
    queued = table.replace("    REPEAT", """    STAY HERE Q = task.queue([1], 1)
    task.close(Q)
    REPEAT""")
    count("queue", queued + calls, ["1", "4"], 2)
    strings = table.replace("[int]", "[string]").replace("I * I", 'string.concat("item", "{I}")')
    count("buffers", strings + calls, ["item1", "item2"], 2)
    count("unreached", danger, ["before"], 0)
    count("effect", "DO IT " + table.replace("    REPEAT", '    TALK TO THE HAND "build"\n    REPEAT')
          + calls, ["build", "1", "build", "4"], 2)
    count("parameter", table.replace("TABLE()", "TABLE(N: int)").replace("128", "N")
          + calls.replace("TABLE()", "TABLE(3)"), ["1", "4"], 2)
    count("callee", "LEARN IT WELL LIMIT() int\n    TAKE IT BACK 3\n\n"
          + table.replace("128", "LIMIT()") + calls, ["1", "4"], 2)
    reached = danger.replace("NEGATIVE", "AFFIRMATIVE")
    for program, diagnostic, output in [
            (reached, b"line 4: division by zero", b"before\n"),
            (reached.replace("7 / I", "9223372036854775807 + (I + 1)"), b"line 4: integer overflow", b"before\n"),
            (reached.replace("XS = list.append(XS, 7 / I)", 'trap("bad {I}")'),
             b"calls.arn:4:9: trap: bad 0", b"before\n"),
            (recur, b"line 1: stack exhausted", b"")]:
        compile_case(program)
        p = run(compiler, "run", source, code=1)
        assert p.stderr.strip() == diagnostic and p.stdout == output, p
    for change, code in [('TALK TO THE HAND 1', "E018"), ('STAY HERE _ = BAD', "E007"),
                         ('STAY HERE _ = 1 + NEGATIVE', "E010"), ('STAY HERE _ = [1 2]', "E005")]:
        source.write_text(table.replace("STAY HERE I = list.length(XS)", change) + calls)
        err = run(compiler, "check", source, code=1).stderr
        assert run(compiler, "emit-c", source, code=1).stderr == err
        info = json.loads(run(compiler, "check", source, "--json", code=1).stderr)
        assert info["code"] == code and info["line"] == 4, info
    scratch = table.replace("    REPEAT", '    STAY HERE _ = string.concat("a", "b")\n    REPEAT')
    count("temporary", scratch + calls, ["1", "4"], 1)
    source.write_text(scratch + calls.rsplit("    TALK", 1)[0])
    clean(compiler, "build", source, "-o", binary, "--profile")
    once = json.loads(run(binary).stderr)["functions"][0]["allocations"]
    assert once > 0
    source.write_text(scratch + calls)
    for mode in ["--profile", "--trace"]:
        clean(compiler, "build", source, "-o", binary, mode)
        p = run(binary)
        assert p.stdout == b"1\n4\n", p
        report = json.loads(p.stderr)
        if mode == "--profile":
            assert report["functions"][0]["allocations"] == 2 * once, report
        else:
            assert [e["event"] for e in report["events"][-4:]] == ["print", "return"] * 2, report
    assert not failures, failures
