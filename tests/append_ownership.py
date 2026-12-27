"""Exercise direct list ownership transfers and ordinary borrowed appends."""
from pathlib import Path
import subprocess
import sys
import tempfile

from call_updates import exercise, run

compiler = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "append.arn"
    for expr, code in [('list.append(XS, "x")', "E010"),
                       ('list.append(XS)', "E021"),
                       ('list.append(XS, MISSING)', "E007")]:
        path.write_text(f"""IT'S SHOWTIME
    LIQUID METAL XS: [int] = []
    XS = {expr}
    TALK TO THE HAND list.length(XS)
""")
        p = subprocess.run([compiler, "check", path], capture_output=True, text=True)
        assert p.returncode == 1 and not p.stdout and code in p.stderr, p

    # The discarded extension leaves an initialized but invisible suffix.
    # Consume only after reading the item, even at a reallocation boundary.
    exercise(compiler, path, """DO IT LEARN IT WELL MARK(X: string) string
    TALK TO THE HAND X
    TAKE IT BACK X

LEARN IT WELL START() [int]
    TAKE IT BACK [1, 2]

IT'S SHOWTIME
    LIQUID METAL XS = [string.concat("a", "!")]
    STAY HERE _ = list.append(XS, string.concat("hidden", "!"))
    XS = list.append(XS, MARK(XS[0]))
    REPEAT list.length(XS) < 7
        XS = list.append(XS, "n-{list.length(XS)}")
    XS = list.append(XS, XS[6])
    STAY HERE OLD = XS
    XS = list.append(XS, XS[0])
    TALK TO THE HAND string.join(OLD, ",")
    TALK TO THE HAND string.join(XS, ",")
    LIQUID METAL A = START()
    A = list.append(A, A[0])
    A = list.append(list.append(A, 4), A[1])
    TALK TO THE HAND A[3]
    TALK TO THE HAND A[4]
    TALK TO THE HAND list.length(START())
""", b"a!\na!,a!,n-2,n-3,n-4,n-5,n-6,n-6\na!,a!,n-2,n-3,n-4,n-5,n-6,n-6,a!\n4\n2\n2\n")

    # Both tasks share their input. Return from inside iteration while a
    # snapshot, its current item and the replacement list are all live.
    expected = b"AFFIRMATIVE\nAFFIRMATIVE\na!,b!,a!,b!\n"
    exercise(compiler, path, """LEARN IT WELL EXTEND(INPUT: [string], TAG: string) bool
    LIQUID METAL XS = INPUT
    REPEAT ITEM in XS
        XS = list.append(XS, string.concat(ITEM, TAG))
        WHAT IF THIS IS A DREAM list.length(XS) == 4
            TAKE IT BACK XS[2] == string.concat("a!", TAG) && XS[3] == string.concat("b!", TAG)
    TAKE IT BACK NEGATIVE

IT'S SHOWTIME
    LIQUID METAL ROW = [string.concat("a", "!"), string.concat("b", "!")]
    HE HAD TO SPLIT
        STAY HERE A = EXTEND(ROW, "1")
        STAY HERE B = EXTEND(ROW, "2")
    TALK TO THE HAND A
    TALK TO THE HAND B
    REPEAT ITEM in ROW
        ROW = list.append(ROW, ITEM)
    TALK TO THE HAND string.join(ROW, ",")
""", expected)
    # ARC counters force tasks inline. Also exercise the threaded runtime.
    assert run(compiler, "run", path) == expected
