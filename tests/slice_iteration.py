"""Check bounded native iteration and the lifetime of its source."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def run(*args, status=0, **kwargs):
    p = subprocess.run(args, capture_output=True, timeout=60, **kwargs)
    assert p.returncode == status, p
    return p


def exercise(program, expected, tasks=False):
    source.write_text(program)
    assert run(compiler, "fmt", source, "--stdout").stdout == source.read_bytes()
    run(compiler, "fmt", source, "--check")
    code = run(compiler, "emit-c", source).stdout
    assert code == run(compiler, "emit-c", source).stdout
    for threaded in ([True, False] if tasks else [False]):
        flags = [] if threaded else ["-DARNIE_ARC_STATS", "-DARNIE_LIST_STATS"]
        run("cc", "-std=c17", "-pthread", "-fsanitize=address,undefined",
            "-fno-sanitize-recover=all", *flags,
            "-x", "c", "-", "-o", exe, input=code)
        for _ in range(4 if threaded else 1):
            p = run(exe, env=dict(os.environ, ARNIE_TASK_TRACE="1"))
            assert p.stdout.splitlines() == expected, p
            if tasks:
                assert p.stderr.count(b" call thread\n" if threaded else b" call inline\n") == 2, p
            if not threaded:
                assert b" live=0 live_bytes=0 " in p.stderr, p
    return p.stderr


program = """DO IT LEARN IT WELL MARK(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

LEARN IT WELL FIRST(XS: [string]) string
    REPEAT X in XS[1..list.length(XS)]
        TAKE IT BACK X
    TAKE IT BACK "missing"

IT'S SHOWTIME
    LIQUID METAL XS = ["skip", "a", string.concat("b", "!"), "c", "d"]
    XS = XS[1..5]
    LIQUID METAL LO = 1
    LIQUID METAL HI = 4
    REPEAT I, X in XS[LO..HI]
        LO = 100
        HI = 0
        XS = ["new"]
        TALK TO THE HAND I
        TALK TO THE HAND X
    TALK TO THE HAND XS[0]
    REPEAT I, X in list.fill(MARK(5), string.concat("a", "!"))[MARK(1)..MARK(4)]
        WHAT IF THIS IS A DREAM I == 0
            GO ON
        TALK TO THE HAND X
        ABORT MISSION
    TALK TO THE HAND FIRST(["skip", string.concat("r", "!")])
    REPEAT _ in XS[1..1]
        TALK TO THE HAND "empty"
    REPEAT _, _ in XS[MARK(0)..MARK(1)]
        TALK TO THE HAND "once"
    REPEAT X in [1, 2, 3, 4][1..4][1..3]
        TALK TO THE HAND X
"""

tasks = """LEARN IT WELL SELECT(XS: [string], LO: int, EXPECTED: string) bool
    LIQUID METAL OUT = ""
    REPEAT X in XS[LO..3]
        OUT = string.concat(OUT, X)
    TAKE IT BACK OUT == EXPECTED

IT'S SHOWTIME
    STAY HERE XS = ["a", string.concat("b", "!"), "c"]
    HE HAD TO SPLIT
        STAY HERE A = SELECT(XS, 0, "ab!c")
        STAY HERE B = SELECT(XS, 1, "b!c")
    TALK TO THE HAND A
    TALK TO THE HAND B
"""

header = """IT'S SHOWTIME
    STAY HERE XS = [1, 2]
    REPEAT _ in XS[BOUNDS]
        TALK TO THE HAND "entered"
"""

guarded = """WHAT THE HELL ARE YOU TROUBLE
    EMPTY

LEARN IT WELL LOAD() ([int], TROUBLE?)
    TAKE IT BACK [1], NO CHANCE

IT'S SHOWTIME
    STAY HERE XS, ERR = LOAD()
    REPEAT X in XS[0..1]
        TALK TO THE HAND X
"""

compiler = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as folder:
    source = Path(folder) / "slice.arn"
    exe = source.with_suffix("")
    exercise(program, b"0 b! 1 c 2 d new 5 1 4 a! r! 0 1 once 3 4".split())
    exercise(tasks, [b"AFFIRMATIVE"] * 2, tasks=True)
    for bounds in ["-1..0", "2..1", "0..3", "3..3", "0..9223372036854775807"]:
        source.write_text(header.replace("BOUNDS", bounds))
        p = run(compiler, "run", source, status=1)
        assert not p.stdout and p.stderr == b"line 3: list range out of bounds\n", p
    for bad, diagnostic in [("NEGATIVE..1", b"E010"), ("0..1.5", b"E010"),
                            ("1..", b"E004"), ("X..1", b"E007")]:
        source.write_text(header.replace("BOUNDS", bad))
        assert diagnostic in run(compiler, "check", source, status=1).stderr
    for bad, diagnostic, token in [(guarded, "E010", "XS"),
                                    (program.replace("XS[1..list.length(XS)]",
                                                     "XS[MARK(1)..list.length(XS)]"),
                                     "E018", "MARK(")]:
        source.write_text(bad)
        error = json.loads(run(compiler, "check", source, "--json", status=1).stderr)
        assert error["version"] == 2 and error["code"] == diagnostic, error
        assert bad[error["start"]:error["end"]] == token, error
        if bad == guarded:
            assert [bad[r["start"]:r["end"]] for r in error["related"]] == ["ERR", "LOAD()"]
    measured = """IT'S SHOWTIME
    STAY HERE XS = list.fill(1024, string.concat("a", "!"))
    REPEAT I, X in XS[1..1023]
        TALK TO THE HAND I
        TALK TO THE HAND X
        ABORT MISSION
"""
    stats = exercise(measured, [b"0", b"a!"])
    assert b"LIST copied_bytes=0 capacity_changes=1\n" in stats, stats
