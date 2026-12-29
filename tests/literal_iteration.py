"""Direct literal headers, snapshot order and checked fallbacks on native builds."""
from pathlib import Path
import subprocess
import sys
import tempfile

from small_allocations import measure


def invoke(*args, error=None):
    p = subprocess.run([compiler, *args], capture_output=True, timeout=60)
    if error:
        assert p.returncode == 1 and not p.stdout and error in p.stderr, p
        return p.stderr
    assert p.returncode == 0 and not p.stderr, p
    return p.stdout


def run(text, expected):
    source.write_text(text)
    source.write_bytes(invoke("fmt", source, "--stdout"))
    invoke("fmt", source, "--check")
    code = invoke("emit-c", source)
    assert code == invoke("emit-c", source)
    assert invoke("run", source) == expected
    return code


def reject(text, error):
    source.write_text(text)
    assert invoke("check", source, error=error) == invoke("emit-c", source, error=error)


def total(values):
    return f"""IT'S SHOWTIME
    LIQUID METAL N = 0
    LIQUID METAL SUM = 0
    REPEAT N < 4
        REPEAT I, X in [{values}]
            SUM += X + I
        N += 1
    TALK TO THE HAND SUM
"""


compiler = sys.argv[1]
with tempfile.TemporaryDirectory() as tmp:
    source = Path(tmp) / "main.arn"
    for values, result in [("N, N + 1, N", b"34\n"), ("2, 3, 2", b"40\n")]:
        code = run(total(values), result)
        observed = measure(compiler, source, result)
        print(values, "requests, peak, retained", observed)
        assert observed == (0, 0, 0)
        assert b" = list_append(v" not in code and b" = list_copy(" not in code.split(b"int main(void){")[1]

    # All three calls precede even a first-item return. A reassignment in
    # the body cannot change the values still to come.
    code = run("""DO IT LEARN IT WELL MARK(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

DO IT LEARN IT WELL FIRST() int
    REPEAT X in [MARK(1), MARK(2), MARK(3)]
        TAKE IT BACK X
    TAKE IT BACK 0

IT'S SHOWTIME
    TALK TO THE HAND FIRST()
    LIQUID METAL N = 7
    REPEAT I, X in [N, N + 1, N]
        N = 20
        WHAT IF THIS IS A DREAM I == 1
            GO ON
        REPEAT Y in [X, X + 1]
            TALK TO THE HAND Y
            ABORT MISSION
        TALK TO THE HAND I
    REPEAT _ in [MARK(4), MARK(5)]
        ABORT MISSION
    REPEAT F in [-0.5, 1.5]
        TALK TO THE HAND F
    REPEAT B in [AFFIRMATIVE, NEGATIVE]
        TALK TO THE HAND B
    REPEAT S in ["a", "b", "a"]
        TALK TO THE HAND S
""", b"1\n2\n3\n1\n7\n0\n7\n2\n4\n5\n-0.5\n1.5\nAFFIRMATIVE\nNEGATIVE\na\nb\na\n")
    # Exclude the shared list_fill definition, which always calls list_copy.
    assert b"List v" not in code and b" = list_append(v" not in code
    assert b" = list_copy((List)" not in code.split(b"int main(void){")[1]
    for n in (16, 17, 128):
        result = f"{n * 6 + 2 * n * (n - 1)}\n".encode()
        code = run(total(", ".join(["N"] * n)), result)
        assert (b" = list_append(v" in code) == (n > 16)
    code = run(total(", ".join(["0"] * 512)), b"523264\n")
    assert b"static const int64_t items" in code and b"List v" not in code
    assert b" = list_copy((List)" not in code.split(b"int main(void){")[1]

    code = run("""IT'S SHOWTIME
    LIQUID METAL XS: [int] = []
    REPEAT X in XS
        TALK TO THE HAND X
    XS = [4, 9]
    REPEAT X in XS
        XS = list.put(XS, 1, 17)
        TALK TO THE HAND X
    REPEAT X in [XS[0], XS[1]][1..2]
        TALK TO THE HAND X
    LIQUID METAL S = string.concat("a", "b")
    REPEAT X in [S, string.concat(S, "c"), S]
        S = "z"
        TALK TO THE HAND X
""", b"4\n9\n17\nab\nabc\nab\n")
    assert b" = list_append(v" in code
    unit = source.with_suffix(".c")
    unit.write_bytes(code)
    exe = source.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-DARNIE_ARC_STATS", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", unit, "-o", exe], check=True)
    p = subprocess.run([exe], capture_output=True, check=True)
    assert b" live=0 live_bytes=0 " in p.stderr and p.stdout == b"4\n9\n17\nab\nabc\nab\n", p

    for items, error in [("", b"E010"), ("[1], [2]", b"E010"), ("1, NEGATIVE", b"E010"),
                         ("1,", b"E004"), ("9223372036854775808", b"E011")]:
        reject(f"IT'S SHOWTIME\n    REPEAT X in [{items}]\n        TALK TO THE HAND X\n", error)
    reject("IT'S SHOWTIME\n    REPEAT X in [1]\n        TALK TO THE HAND X\n    TALK TO THE HAND X\n", b"E007")
    source.write_text("""IT'S SHOWTIME
    LIQUID METAL N = 0
    REPEAT _ in [1, 1 / N]
        TALK TO THE HAND "late"
        ABORT MISSION
""")
    invoke("run", source, error=b"line 3: division by zero")
    reject("""DO IT LEARN IT WELL MARK() int
    TALK TO THE HAND 1
    TAKE IT BACK 1

LEARN IT WELL BAD() int
    REPEAT X in [0, MARK()]
        TAKE IT BACK X
    TAKE IT BACK 0

IT'S SHOWTIME
    TALK TO THE HAND BAD()
""", b"E018")
    reject("""WHAT THE HELL ARE YOU PROBLEM
    MISSING

LEARN IT WELL PAIR() (int, PROBLEM?)
    TAKE IT BACK 2, NO CHANCE

IT'S SHOWTIME
    STAY HERE N, ERROR = PAIR()
    REPEAT X in [N, 3]
        TALK TO THE HAND X
""", b"E010: check that the error is NO CHANCE")
    # Four 16-element computed loops fill the declaration budget.
    body = "    REPEAT X in [" + ", ".join(["N"] * 16) + "]\n        SUM += X\n"
    code = run("IT'S SHOWTIME\n    STAY HERE N = 1\n    LIQUID METAL SUM = 0\n" +
               body * 5 + "    TALK TO THE HAND SUM\n", b"80\n")
    assert code.count(b" = list_append(v") == 16
