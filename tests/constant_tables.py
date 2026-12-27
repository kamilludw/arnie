"""Count fresh tables independently of growth, including in native task threads."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def command(*args, code=0, **kwargs):
    p = subprocess.run(args, capture_output=True, timeout=60, **kwargs)
    assert p.returncode == code, p
    if code:
        assert not p.stdout, p
        return p.stderr
    assert not p.stderr, p
    return p.stdout


def check(program, lines, tables, threads=False):
    source.write_text(program)
    source.write_bytes(command(compiler, "fmt", source, "--stdout"))
    command(compiler, "fmt", source, "--check")
    c = command(compiler, "emit-c", source)
    assert c == command(compiler, "emit-c", source)
    # ARNIE_MAP_STATS would force tasks inline. Count empty inputs instead.
    marker = b"    Table *s = malloc(sizeof *s);"
    assert c.count(marker) == 1
    c = b"static _Atomic unsigned constructions;\n" + c.replace(
        marker, b"    if (!m.store) ++constructions;\n" + marker)
    end = b"return 0;\n}\n"
    assert c.endswith(end)
    c = c[:-len(end)] + b'printf("tables=%u\\n", constructions);\n' + end
    for threaded in ([True, False] if threads else [False]):
        flags = [] if threaded else ["-DARNIE_ARC_STATS"]
        if not threaded:
            # Report even when the instrumentation returns from main early.
            unit = c.replace(b"return arc_report();", b"if (arc_report()) return 1;")
        else:
            unit = c
        command("cc", "-std=c17", "-pthread", "-fsanitize=address,undefined",
                "-fno-sanitize-recover=all", *flags, "-x", "c", "-", "-o", exe, input=unit)
        env = dict(os.environ, ARNIE_TASK_TRACE="1") if threads else None
        p = subprocess.run([exe], env=env, capture_output=True, text=True, timeout=30)
        assert p.returncode == 0 and p.stdout.splitlines()[:-1] == lines, p
        if threads:
            mode = "thread" if threaded else "inline"
            assert p.stderr.count(f" call {mode}\n") == 2, p
        if not threaded:
            assert " live=0 live_bytes=0 " in p.stderr, p
        result = p.stdout.splitlines()[-1]
        print(source.stem, result, "expected", tables)
        if result != f"tables={tables}":
            failures.append(result)


loops = r'''IT'S SHOWTIME
    LIQUID METAL I = 0
    REPEAT set.contains({0, 1}, I)
        LIQUID METAL M = {"a\0": "one", "i": "two", "a\0": "last"}
        LIQUID METAL S = {"\{x\}", "é", "\{x\}", "\\", "\"", "\n"}
        REPEAT K, V in M
            TALK TO THE HAND "{K} {V}"
        REPEAT X in S
            TALK TO THE HAND X
        M = map.put(M, "i", "changed")
        S = set.add(S, "extra")
        TALK TO THE HAND set.length(S)
        TALK TO THE HAND set.contains({-9223372036854775808, 9223372036854775807}, I)
        TALK TO THE HAND {0: -0.5, 1: 1.0}[I] != NO CHANCE
        TALK TO THE HAND set.length({NEGATIVE, AFFIRMATIVE})
        I += 1
'''
parallel = '''LEARN IT WELL READ(KEY: string) int
    LIQUID METAL I = 0
    LIQUID METAL SUM = 0
    REPEAT I < 100
        WHAT IF THIS IS A DREAM set.contains({"a", "b"}, KEY)
            STAY HERE FOUND = {"a": 2, "b": 3}[KEY]
            WHAT IF THIS IS A DREAM FOUND != NO CHANCE
                SUM += FOUND
        I += 1
    TAKE IT BACK SUM

IT'S SHOWTIME
    HE HAD TO SPLIT
        STAY HERE A = READ("a")
        STAY HERE B = READ("b")
    TALK TO THE HAND A
    TALK TO THE HAND B
'''
dynamic = '''DO IT LEARN IT WELL MARK(X: int) int
    TALK TO THE HAND X
    TAKE IT BACK X

IT'S SHOWTIME
    REPEAT I in [1, 2]
        STAY HERE M = {MARK(I): MARK(3), MARK(I): MARK(4)}
        TALK TO THE HAND map.length(M)
        TALK TO THE HAND set.contains({MARK(5), I}, I)
        TALK TO THE HAND set.contains({"{I}"}, "1")
        TALK TO THE HAND map.length({"x": I})
'''

returned = '''LEARN IT WELL NAMES() {int: string}
    TAKE IT BACK {1: "first", 2: "second"}

LEARN IT WELL IDS() {int}
    TAKE IT BACK {3, 2}

IT'S SHOWTIME
    LIQUID METAL M = NAMES()
    LIQUID METAL S = IDS()
    M = map.put(M, 1, "new")
    S = set.add(S, 0)
    REPEAT X in M
        TALK TO THE HAND X
    REPEAT X in NAMES()
        TALK TO THE HAND X
    TALK TO THE HAND set.length(S)
    TALK TO THE HAND set.length(IDS())
'''

compiler = Path(sys.argv[1]).resolve()
failures = []
with tempfile.TemporaryDirectory() as folder:
    source = Path(folder) / "loop.arn"
    exe = source.with_suffix("")
    check(loops, ["a\0 last", "i two", "{x}", "é", "\\", '"', "", "", "6",
                  "NEGATIVE", "AFFIRMATIVE", "2"] * 2, 6)
    source = source.with_name("parallel.arn")
    check(parallel, ["200", "300"], 2, True)
    source = source.with_name("dynamic.arn")
    check(dynamic, ["1", "3", "1", "4", "1", "5", "AFFIRMATIVE", "AFFIRMATIVE", "1",
                    "2", "3", "2", "4", "1", "5", "AFFIRMATIVE", "NEGATIVE", "1"], 8)
    source = source.with_name("returned.arn")
    check(returned, ["new", "second", "first", "second", "3", "2"], 2)
    source.write_text(dynamic.split("IT'S SHOWTIME")[0] + """LEARN IT WELL BAD() {int}
    TAKE IT BACK {1, MARK(2)}

IT'S SHOWTIME
    TALK TO THE HAND set.length(BAD())
""")
    assert b"E018" in command(compiler, "emit-c", source, code=1)
    for expr, error in [('{"a": 1, "i": "bad"}', "E010"), ('{1, NEGATIVE}', "E010"),
                        ('{1, UNKNOWN}', "E007"), ('{"a": 1, "b"}', "E005"),
                        ('{9223372036854775808}', "E011"), ('{1 / 0}', "E012"),
                        (r'{"\z"}', "E006")]:
        source.write_text(f"IT'S SHOWTIME\n    REPEAT X in [1]\n        TALK TO THE HAND X\n"
                          f"        STAY HERE _ = {expr}\n")
        diagnostic = command(compiler, "check", source, code=1)
        assert command(compiler, "emit-c", source, code=1) == diagnostic
        info = json.loads(command(compiler, "check", source, "--json", code=1))
        assert info["code"] == error and info["line"] == 4, info
    assert not failures, failures
