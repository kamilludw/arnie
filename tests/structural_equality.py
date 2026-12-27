"""Native value semantics, explicit errors, generated C ownership and IR boundaries."""
from pathlib import Path
import subprocess
import sys
import tempfile


def invoke(command, *args, error=None):
    p = subprocess.run([sys.argv[1], command, source, *args], capture_output=True)
    if error:
        assert p.returncode == 1 and error.encode() in p.stderr and not p.stdout, p
    else:
        assert p.returncode == 0 and not p.stderr, p
    return p.stdout


def execute(program, expected):
    source.write_text(program)
    formatted = invoke("fmt", "--stdout")
    source.write_bytes(formatted)
    invoke("fmt", "--check")
    assert invoke("fmt", "--stdout") == formatted
    code = invoke("emit-c")
    assert invoke("emit-c") == code
    exe = source.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-fsanitize=address,undefined", "-DARNIE_ARC_STATS",
                    "-fno-sanitize-recover=all", "-x", "c", "-", "-o", exe],
                   input=code, check=True)
    p = subprocess.run([exe], capture_output=True, check=True)
    assert p.stdout.decode().splitlines() == expected, p
    assert b" live=0 live_bytes=0 " in p.stderr, p


nested = r"""WHAT'S IN THIS BATCH
    ROWS: [ROW]
    CHOICE: ROW?
    KEYS: {bytes}

WHAT'S IN THIS ROW
    TAG: KIND
    VALUE: string?

WHAT THE HELL ARE YOU KIND
    EMPTY
    SOME(float, bytes)

LEARN IT WELL SAME(A: BATCH, B: BATCH) bool
    TAKE IT BACK A==B

DO IT LEARN IT WELL MAKE(I: int) BATCH
    TALK TO THE HAND I
    STAY HERE S = string.concat("a", "\0b")
    STAY HERE X = ROW(VALUE = S, TAG = KIND.SOME(-0.0, bytes.encode(S)))
    TAKE IT BACK BATCH(ROWS = [X], CHOICE = X, KEYS = {bytes.encode(S), bytes.fromInt(0)})

IT'S SHOWTIME
    TALK TO THE HAND MAKE(1)==MAKE(2)
    STAY HERE A = MAKE(3)
    STAY HERE R = ROW(TAG = KIND.SOME(0.0, bytes.encode("a\0b")), VALUE = "a\0b")
    STAY HERE B = BATCH(CHOICE = R, KEYS = {bytes.fromInt(0), bytes.encode("a\0b")}, ROWS = [R])
    TALK TO THE HAND SAME(A, B)
    TALK TO THE HAND A != BATCH(ROWS = B.ROWS, CHOICE = NO CHANCE, KEYS = B.KEYS)
    TALK TO THE HAND A != BATCH(ROWS = B.ROWS, CHOICE = ROW(TAG = R.TAG, VALUE = "a\0c"), KEYS = B.KEYS)
    TALK TO THE HAND A != BATCH(ROWS = B.ROWS, CHOICE = R, KEYS = {})
    STAY HERE NIL = ROW(TAG = KIND.EMPTY, VALUE = NO CHANCE)
    TALK TO THE HAND [NIL] == [ROW(VALUE = NO CHANCE, TAG = KIND.EMPTY)]
    TALK TO THE HAND [NIL.TAG] != [R.TAG]
    STAY HERE NAN = 0.0 / 0.0
    STAY HERE BAD = [ROW(TAG = KIND.SOME(NAN, bytes.fromInt(1)), VALUE = NO CHANCE)]
    TALK TO THE HAND BAD != BAD
    TALK TO THE HAND [NAN] == [NAN]
    TALK TO THE HAND NEGATIVE && MAKE(4) == MAKE(5)
"""

collections = r"""LEARN IT WELL VALUES() [int]
    TAKE IT BACK [-9223372036854775808, 9223372036854775807]

IT'S SHOWTIME
    STAY HERE EMPTY: [int] = []
    TALK TO THE HAND EMPTY == VALUES()[0..0]
    TALK TO THE HAND VALUES() == [-9223372036854775808, 9223372036854775807]
    TALK TO THE HAND [1] == [1]
    TALK TO THE HAND [1, 2] == [2, 1]
    TALK TO THE HAND [-0.0] == [0.0]
    TALK TO THE HAND [NEGATIVE] != [AFFIRMATIVE]
    TALK TO THE HAND [bytes.encode("a\0b")] != [bytes.encode("a\0c")]
    LIQUID METAL XS = [string.concat("a", "b")]
    STAY HERE OLD = XS
    XS = list.append(XS, "c")
    TALK TO THE HAND OLD != XS
    TALK TO THE HAND OLD == XS[0..1]
    TALK TO THE HAND OLD[0]
    STAY HERE NONE: {int} = {}
    TALK TO THE HAND NONE == set.delete({1}, 1)
    TALK TO THE HAND {NEGATIVE, AFFIRMATIVE} == {AFFIRMATIVE, NEGATIVE}
    TALK TO THE HAND {1, 2, 1} == {2, 1}
    TALK TO THE HAND {-1, 0} != {0, 1}
    TALK TO THE HAND {"a\0b"} != {"a\0c"}
    LIQUID METAL KEYS = {"b", "a"}
    STAY HERE SAVED = KEYS
    KEYS = set.add(KEYS, "c")
    TALK TO THE HAND KEYS != SAVED
    TALK TO THE HAND SAVED == {"a", "b"}
    REPEAT K in SAVED
        TALK TO THE HAND K
"""

with tempfile.TemporaryDirectory() as directory:
    source = Path(directory) / "values.arn"
    yes, no = "AFFIRMATIVE", "NEGATIVE"
    execute(nested, ["1", "2", yes, "3"] + [yes] * 7 + [no, no])
    execute(collections, [yes] * 3 + [no] + [yes] * 5 + ["ab"] + [yes] * 7 + ["b", "a"])

    execute("""LEARN IT WELL MATCH(XS: [int]) (int) => bool
    TAKE IT BACK (X: int) bool => [X, 2] == XS

IT'S SHOWTIME
    STAY HERE F = MATCH([1, 2])
    TALK TO THE HAND F(1)
    TALK TO THE HAND F(3)
""", [yes, no])

    declarations = """WHAT'S IN THIS A
    X: int

WHAT'S IN THIS B
    X: int

WHAT'S IN THIS DATA
    M: {string: int}

WHAT'S IN THIS WRAPPER
    ITEMS: [DATA]

IT'S SHOWTIME
    STAY HERE _ = """
    for expr in ['[1] == [1.0]', '{1} != {AFFIRMATIVE}', '[1] == {1}', 'A(X = 1) == B(X = 1)',
                 'A(X = 1) < A(X = 1)', '[1] > [1]', '{1} <= {1}', '[1] == [1] == [1]',
                 '{1: 1} == {1: 1}', '[{"x": 1}] == [{"x": 1}]', 'DATA(M = {}) == DATA(M = {})',
                 'WRAPPER(ITEMS = []) != WRAPPER(ITEMS = [])']:
        source.write_text(declarations + expr + "\n")
        invoke("check", error="E010")
    source.write_text(declarations + "[1] == [MISSING]\n")
    invoke("check", error="E007")
    source.write_text(declarations + "[1] == [1\n")
    invoke("check", error="E005")
    source.write_text("""DO IT LEARN IT WELL READ() [int]
    TALK TO THE HAND 1
    TAKE IT BACK [1]

LEARN IT WELL TEST() bool
    TAKE IT BACK READ() == [1]

IT'S SHOWTIME
    TALK TO THE HAND TEST()
""")
    invoke("check", error="E018")
    source.write_text("""TRUST ME NAMED
    LEARN IT WELL LABEL() string

WHAT'S IN THIS USER
    NAME: string

YOU ARE JOHN CONNOR NAMED for USER
    LEARN IT WELL LABEL() string
        TAKE IT BACK self.NAME

LEARN IT WELL TEST(A: NAMED) bool
    TAKE IT BACK A == A

IT'S SHOWTIME
    TALK TO THE HAND TEST(USER(NAME = "Jo"))
""")
    invoke("check", error="E010: incompatible comparison")
    source.write_text("""LEARN IT WELL TEST(F: (int) => int) bool
    TAKE IT BACK F == F

IT'S SHOWTIME
    TALK TO THE HAND TEST((X: int) int => X)
""")
    invoke("check", error="E010: expected a scalar value")
    source.write_text("""WHAT'S IN THIS A
    X: int

IT'S SHOWTIME
    STAY HERE X: A? = NO CHANCE
    TALK TO THE HAND X == X
""")
    invoke("check", error="E010: check against NO CHANCE")
    if Path(sys.argv[1]).name == "arnie":
        for expr in ["[1] == [1]", "{1} != {1}", "A(X = 1) == A(X = 1)"]:
            source.write_text("WHAT'S IN THIS A\n    X: int\n\nIT'S SHOWTIME\n    TALK TO THE HAND " + expr + "\n")
            invoke("check")
            for command in ("ir", "ir-opt", "emit-ir"):
                invoke(command, error="unsupported IR body")

    # Unrelated types should not grow the C output, even for scalar comparisons.
    declarations = "".join(f"WHAT'S IN THIS DATA_{i}\n    X: int\n\n" for i in range(500))
    for expr in ("[1][0]", "[1][0] == 1", "[1] == [1]"):
        source.write_text(declarations + "IT'S SHOWTIME\n    TALK TO THE HAND " + expr + "\n")
        code = invoke("emit-c")
        assert len(code) < 45000 and b"equalRecord" not in code, (expr, len(code))
        if expr != "[1] == [1]":
            assert b"equalList" not in code

    # Both modules compare the same nominal type. Exercise cold and warm caches.
    lib = source.parent / "ROUTES"
    lib.mkdir()
    (lib / "api.arn").write_text("""## Route identity.
TURN IT ON WHAT'S IN THIS TRIP
    DAYS: {int}

## Check a list of routes.
TURN IT ON LEARN IT WELL MATCH(X: TRIP) bool
    TAKE IT BACK [X] == [TRIP(DAYS = {2, 1})]
""")
    source.write_text("""I HAVE DETAILED FILES ROUTES

IT'S SHOWTIME
    STAY HERE X = ROUTES.TRIP(DAYS = {1, 2})
    TALK TO THE HAND ROUTES.MATCH(X)
    TALK TO THE HAND X == X
""")
    exe = source.with_suffix("")
    for jobs in ("1", "2", "2"):
        invoke("build", "-o", exe, "--cache", source.parent / ("cache" + jobs), "--jobs", jobs)
        assert subprocess.check_output([exe]) == b"AFFIRMATIVE\nAFFIRMATIVE\n"
