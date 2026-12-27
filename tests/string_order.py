"""Compare every pair with Python bytes, then trace string keys and ARC."""
from bisect import bisect_left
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


def execute(code, expected, *flags):
    c = source.with_suffix(".c")
    c.write_bytes(code)
    exe = source.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-fsanitize=address,undefined", "-DARNIE_ARC_STATS",
                    "-fno-sanitize-recover=all", *flags, c, "-o", exe], check=True)
    p = subprocess.run([exe], capture_output=True, check=True)
    assert p.stdout == expected, p
    assert b" live=0 live_bytes=0 " in p.stderr, p


with tempfile.TemporaryDirectory() as directory:
    source = Path(directory) / "order.arn"
    for expr, diagnostic in [
        ('1 > "a"', "E010"), ('"a" <= 0', "E010"), ('"a" < "b" < "c"', "E010"),
        ('bytes.encode("a") < bytes.encode("b")', "E010"),
        ('[1].lowerbound("a", (X: int) int => X)', "E010"),
        ('[1].lowerbound(0, (X: int) string => "x")', "E010"),
        ('[1].lowerbound("a")', "E021"), ('[1].sortby(TRACE)', "E018"),
        ('[1].lowerbound("", TRACE)', "E018"), ('[1].sortby((X: int) float => 1.0)', "E010"),
        ('[1].sortby((X: int) string => UNKNOWN)', "E007"),
    ]:
        source.write_text("""DO IT LEARN IT WELL TRACE(X: int) string
    TALK TO THE HAND X
    TAKE IT BACK "a"

IT'S SHOWTIME
    STAY HERE _ = """ + expr + "\n")
        invoke("check", error=diagnostic)

    words = ["猫", "é", "a\0z", "é", "A", "", "\0", "a", "a\0a", "a", "😀", "\ue000", "z"]
    literals = ", ".join('"' + s.replace("\0", r"\0") + '"' for s in words)
    values = [s.encode() for s in words]
    ordered = sorted(values)
    source.write_text(f"""LEARN IT WELL ID(S: string) string
    TAKE IT BACK S

IT'S SHOWTIME
    STAY HERE XS = [{literals}]
    STAY HERE YS = XS.sortby(ID)
    REPEAT X in XS
        REPEAT Y in XS
            TALK TO THE HAND X < Y
            TALK TO THE HAND X <= Y
            TALK TO THE HAND X > Y
            TALK TO THE HAND X >= Y
        TALK TO THE HAND YS.lowerbound(X, ID)
    REPEAT X in YS
        TALK TO THE HAND X
""")
    expected = bytearray()
    for x in values:
        for y in values:
            for result in (x < y, x <= y, x > y, x >= y):
                expected.extend(b"AFFIRMATIVE\n" if result else b"NEGATIVE\n")
        expected.extend(f"{bisect_left(ordered, x)}\n".encode())
    expected.extend(b"\n".join(ordered) + b"\n")
    execute(invoke("emit-c"), expected)

    source.write_text("""LEARN IT WELL KEY(X: string) string
    TAKE IT BACK string.concat(X, "!")

DO IT LEARN IT WELL MARK(X: string) string
    TALK TO THE HAND X
    TAKE IT BACK string.concat(X, "")

DO IT LEARN IT WELL ITEMS() [string]
    TALK TO THE HAND "items"
    TAKE IT BACK [string.concat("c", ""), "a", "b"]

DO IT LEARN IT WELL FACTORY(N: int) (string) => string
    TALK TO THE HAND N
    STAY HERE PREFIX = string.concat("x", "y")
    TAKE IT BACK (X: string) string => string.concat(PREFIX, X)

IT'S SHOWTIME
    TALK TO THE HAND MARK("a") < MARK("b")
    STAY HERE EMPTY: [string] = []
    TALK TO THE HAND EMPTY.sortby(KEY).lowerbound("", KEY)
    STAY HERE XS = ITEMS().sortby(FACTORY(1))
    STAY HERE ALIAS = XS
    TALK TO THE HAND XS.lowerbound(MARK("xyz"), FACTORY(2))
    STAY HERE SORTED = ITEMS().sortby(KEY)
    TALK TO THE HAND SORTED.lowerbound("b!", KEY)
    TALK TO THE HAND ALIAS[0]
    TALK TO THE HAND SORTED[2]
""")
    formatted = invoke("fmt", "--stdout")
    source.write_bytes(formatted)
    assert invoke("fmt", "--stdout") == formatted
    signature = b"static String * fn0(String * v1) {"
    code = invoke("emit-c")
    assert code.count(signature) == 1
    execute(code.replace(signature, signature + b" puts(v1->bytes);"),
            b"a\nb\nAFFIRMATIVE\n0\nitems\n1\nxyz\n2\n3\nitems\nc\na\nb\nb\na\n1\na\nc\n")

    # Public scalar IR used to route every string comparison to equality.
    source.write_text(r"""IT'S SHOWTIME
    STAY HERE S = string.concat("a", "\0b")
    TALK TO THE HAND S > "a"
    TALK TO THE HAND S <= "a\0a"
    TALK TO THE HAND S < "猫"
    TALK TO THE HAND "é" >= "猫"
""")
    execute(invoke("emit-c"), b"AFFIRMATIVE\nNEGATIVE\nAFFIRMATIVE\nNEGATIVE\n")
    if Path(sys.argv[1]).name == "arnie":
        execute(invoke("emit-ir"), b"AFFIRMATIVE\nNEGATIVE\nAFFIRMATIVE\nNEGATIVE\n",
                "-Werror=unused-function")
