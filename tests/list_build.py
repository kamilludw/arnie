"""Native list construction, checked lengths, ownership and visible copy counts."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from call_updates import exercise, run


compiler = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "build.arn"

    def reject(source, code):
        path.write_text(source)
        p = subprocess.run([compiler, "check", path, "--json"], capture_output=True, timeout=30)
        assert p.returncode == 1 and not p.stdout and json.loads(p.stderr)["code"] == code, (source, p)

    for call, error in [
        ("fill()", "E021"), ("fill(2)", "E021"), ("fill(2, 4, 5)", "E021"),
        ("concat([1])", "E021"), ("concat([1], [2], [3])", "E021"),
        ("concat(1, [2])", "E010"), ("concat([1], 2)", "E010"),
        ('concat([1], ["x"])', "E010"), ("concat([], [])", "E010"),
        ("fill(1.0, 2)", "E010"), ("fill(2, [])", "E010"),
        ("fill(2, [1])", "E010"), ("fill(2, NO CHANCE)", "E010"),
        ("fill(2, MISSING)", "E007"), ("fill(1, {})", "E010"),
        ('concat([{1: 2}], [{"x": 2}])', "E010")
    ]:
        reject(f"IT'S SHOWTIME\n    STAY HERE _ = list.{call}\n", error)

    reject("""DO IT LEARN IT WELL READ() int
    TALK TO THE HAND 0
    TAKE IT BACK 1

LEARN IT WELL BAD() [int]
    TAKE IT BACK list.fill(0, READ())

IT'S SHOWTIME
    TALK TO THE HAND list.length(BAD())
""", "E018")

    # No brackets anywhere in the program to trigger list runtime detection.
    exercise(compiler, path, """IT'S SHOWTIME
    TALK TO THE HAND list.length(list.fill(3, 7))
""", b"3\n")

    exercise(compiler, path, """DO IT LEARN IT WELL TRACE(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

LEARN IT WELL EMPTY() [int]
    TAKE IT BACK list.concat([], [])

IT'S SHOWTIME
    STAY HERE XS = list.concat(list.fill(TRACE(2), TRACE(4)), [TRACE(7)])
    TALK TO THE HAND XS == [4, 4, 7]
    TALK TO THE HAND list.length(list.fill(TRACE(0), TRACE(8)))
    TALK TO THE HAND list.length(EMPTY())
    TALK TO THE HAND list.concat([], XS) == list.concat(XS, [])
    STAY HERE MAPS: [{int: string}] = list.concat(list.fill(1, {}), [{}])
    TALK TO THE HAND map.length(MAPS[1])
""", b"2\n4\n7\nAFFIRMATIVE\n0\n8\n0\n0\nAFFIRMATIVE\n0\n")

    exercise(compiler, path, """WHAT'S IN THIS BOX
    LABEL: string

WHAT THE HELL ARE YOU TOKEN
    WORD(string)

LEARN IT WELL COPIES(S: string) [BOX]
    TAKE IT BACK list.fill(3, BOX(LABEL = string.concat(S, "!")))

IT'S SHOWTIME
    LIQUID METAL XS = COPIES("x")
    STAY HERE _ = list.append(XS, BOX(LABEL = "hidden"))
    STAY HERE OLD = XS
    XS = list.concat(XS, XS)
    XS = list.put(XS, 0, BOX(LABEL = "y"))
    TALK TO THE HAND list.length(XS)
    TALK TO THE HAND OLD[0].LABEL
    TALK TO THE HAND XS[3].LABEL
    TALK TO THE HAND XS[5].LABEL
    LIQUID METAL WORDS = list.fill(2, TOKEN.WORD(string.concat("a", "b")))
    WORDS = list.fill(3, WORDS[0])
    TALK TO THE HAND WORDS[2] == TOKEN.WORD("ab")
    STAY HERE DATA = list.fill(3, bytes.encode("hi"))
    TALK TO THE HAND bytes.length(DATA[2])
    LIQUID METAL ROWS = list.fill(2, {"a": string.concat("b", "!")})
    ROWS = list.concat(ROWS, ROWS)
    ROWS = list.put(ROWS, 0, {})
    REPEAT S in ROWS[3]
        TALK TO THE HAND S
""", b"6\nx!\nx!\nx!\nAFFIRMATIVE\n2\nb!\n")

    # ARC counters serialize tasks. Also run with the ordinary threaded runtime.
    expected = b"5\n6\nok!\n"
    exercise(compiler, path, """LEARN IT WELL JOIN(XS: [string], N: int) int
    STAY HERE YS = list.concat(XS, list.fill(N, XS[0]))
    TAKE IT BACK string.length(YS[N]) + list.length(YS)

IT'S SHOWTIME
    STAY HERE XS = [string.concat("ok", "!")]
    HE HAD TO SPLIT
        STAY HERE A = JOIN(XS, 1)
        STAY HERE B = JOIN(XS, 2)
    TALK TO THE HAND A
    TALK TO THE HAND B
    TALK TO THE HAND XS[0]
""", expected)
    assert run(compiler, "run", path) == expected

    calls = [f"list.fill({n}, 1)" for n in (-1, -2**63, 2**63-1, 2**61)]
    path.write_text("".join(f"""COME OVER AND FIND OUT "bad {i}"
    STAY HERE _ = {call}

""" for i, call in enumerate(calls)))
    p = subprocess.run([compiler, "test", path, "--json"], capture_output=True, timeout=30)
    assert p.returncode == 1 and not p.stderr, p
    tests = json.loads(p.stdout)["tests"]
    assert len(tests) == len(calls)
    for test, call in zip(tests, calls):
        assert not test["passed"] and test["message"] == "list range out of bounds", test
        assert path.read_bytes()[test["start"]:test["end"]] == call.encode(), test

    path.write_text("""DO IT LEARN IT WELL TRACE(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

IT'S SHOWTIME
    STAY HERE _ = list.fill(TRACE(-1), TRACE(7))
""")
    p = subprocess.run([compiler, "run", path], capture_output=True, timeout=30)
    assert (p.returncode, p.stdout, p.stderr) == (1, b"-1\n7\n", b"line 6: list range out of bounds\n"), p

    # Old method names on a local named list keep their meanings.
    path.write_text("""TRUST ME Reader
    LEARN IT WELL concat(n: int) int
    LEARN IT WELL fill(n: int) int

WHAT'S IN THIS Meter
    value: int

YOU ARE JOHN CONNOR Reader for Meter
    LEARN IT WELL concat(n: int) int
        TAKE IT BACK self.value + n
    LEARN IT WELL fill(n: int) int
        TAKE IT BACK self.value - n

IT'S SHOWTIME
    STAY HERE list = Meter(value = 40)
    TALK TO THE HAND list.concat(2)
    TALK TO THE HAND list.fill(3)
""")
    assert run(compiler, "--legacy-names", "run", path) == b"42\n37\n"

    # Exercise the same guard with synthetic lengths that cannot be allocated.
    path.write_text("""IT'S SHOWTIME
    TALK TO THE HAND list.length(list.concat([1], [2]))
""")
    c = run(compiler, "emit-c", path)
    unit = path.with_suffix(".c")
    unit.write_bytes(b"#define main entry\n" + c + b"""
#undef main
int main(void) {
    if (!list_fits(0,0,8) || !list_fits(10,20,8) ||
        list_fits(INT64_MAX,1,1) || list_fits(1,INT64_MAX,1) ||
        list_fits(INT64_MAX/8,1,8)) return 2;
    return entry();
}
""")
    exe = path.with_suffix("")
    run("cc", "-std=c17", "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
        unit, "-o", exe)
    assert run(exe) == b"2\n"
