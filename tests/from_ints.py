"""Check bulk octets against the scalar path, including ownership and checked faults."""
from pathlib import Path
import subprocess
import sys
import tempfile


def invoke(command, *args, error=None):
    p = subprocess.run([sys.argv[-1], command, path, *args], capture_output=True, timeout=30)
    if error:
        assert p.returncode == 1 and not p.stdout and error in p.stderr, p
    else:
        assert p.returncode == 0 and not p.stderr, p
    return p.stdout


def cases():
    path.write_text("""IT'S SHOWTIME
    TALK TO THE HAND bytes.length(bytes . fromInts ( [] ))
""")
    assert invoke("run") == b"0\n"
    canonical = invoke("fmt", "--stdout")
    assert b"bytes.fromInts([])" in canonical
    path.write_bytes(canonical)
    assert invoke("fmt", "--stdout") == canonical
    assert invoke("run") == b"0\n"

    for expr, code in [("()", "E021"), ("([1], [2])", "E021"), ("([1]", "E021"),
                       ("(UNKNOWN)", "E007"), ("(1)", "E010"), ('(["a"])', "E010"),
                       ("([1.0])", "E010"), ("([AFFIRMATIVE])", "E010"),
                       ("([1]) + 1", "E010")]:
        path.write_text("IT'S SHOWTIME\n    STAY HERE _ = bytes.fromInts" + expr + "\n")
        invoke("check", error=code.encode())

    for xs in [[-1, 0], [0, 256], [-2**63], [2**63 - 1], [0, 2**32, 1]]:
        path.write_text(f"IT'S SHOWTIME\n    STAY HERE _ = bytes.fromInts({xs})\n")
        invoke("check")
        invoke("run", error=b"line 2: byte range out of bounds\n")

    path.write_text("""DO IT LEARN IT WELL MARK(X: int) int
    TALK TO THE HAND X
    TAKE IT BACK X

LEARN IT WELL PACK(XS: [int]) bytes
    TAKE IT BACK bytes.fromInts(XS)

IT'S SHOWTIME
    STAY HERE DATA = bytes.fromInts([MARK(255), MARK(0), MARK(1)])
    TALK TO THE HAND bytes.at(DATA, 1)
    TALK TO THE HAND PACK([0]) == bytes.fromInt(0)
    LIQUID METAL XS: [int] = []
    LIQUID METAL SCALAR = bytes.encode("")
    LIQUID METAL N = 0
    REPEAT N < 256
        XS = list.append(XS, N)
        SCALAR = bytes.concat(SCALAR, bytes.fromInt(N))
        N += 1
    STAY HERE COPY = XS
    STAY HERE BULK = PACK(XS)
    REPEAT X in XS
        TALK TO THE HAND X
    XS = list.put(XS, 0, 255)
    TALK TO THE HAND COPY[0]
    TALK TO THE HAND BULK == SCALAR
    TALK TO THE HAND PACK(XS) != BULK
    TALK TO THE HAND PACK(COPY[1..255]) == bytes.slice(BULK, 1, 255)
""")
    invoke("fmt", "--check")
    code = invoke("emit-c")
    assert invoke("emit-c") == code
    exe = path.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-O2", "-DARNIE_ARC_STATS",
                    "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "-x", "c", "-", "-o", exe], input=code, check=True)
    p = subprocess.run([exe], capture_output=True, check=True, timeout=30)
    assert b" live=0 live_bytes=0 " in p.stderr and p.stderr.count(b"\n") == 1, p
    values = b"".join(b"%d\n" % n for n in range(256))
    assert p.stdout == b"255\n0\n1\n0\nAFFIRMATIVE\n" + values + b"0\n" + b"AFFIRMATIVE\n"*3, p


with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "main.arn"
    cases()
