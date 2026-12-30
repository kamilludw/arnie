"""Check bulk octets against the scalar path, including ownership and checked faults."""
from pathlib import Path
import subprocess
import sys
import tempfile

from small_allocations import meter

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import rss, run, slow, stats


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


def compare(compilers):
    # Include identical input construction and full checksum in both release runs.
    scalar = """    LIQUID METAL DATA = bytes.encode("")
    REPEAT X in XS
        DATA = bytes.concat(DATA, bytes.fromInt(X))"""
    bulk = "    STAY HERE DATA = bytes.fromInts(XS)"
    expected = b"1048576\n267386880\n"
    binaries = []
    for i, (driver, body) in enumerate(zip(compilers, (scalar, bulk))):
        path.write_text(f"""IT'S SHOWTIME
    STAY HERE XS = list.fill(1048576, 255)
{body}
    LIQUID METAL TOTAL = 0
    LIQUID METAL I = 0
    REPEAT I < bytes.length(DATA)
        TOTAL += bytes.at(DATA, I)
        I += 1
    TALK TO THE HAND bytes.length(DATA)
    TALK TO THE HAND TOTAL
""")
        exe = path.with_name(f"pack{i}")
        run([driver, "build", path, "-o", exe, "--release"], b"")
        run([exe], expected)
        binaries.append(exe)
        code = subprocess.check_output([driver, "emit-c", path], text=True)
        unit = meter + code.replace("int main(void){", "int program(void){") + r"""
int main(void) {
    int rc = program();
    assert(!live);
    printf("%zu %zu\n",requests,peak);
    return rc;
}
"""
        probe = path.with_name("probe")
        subprocess.run(["cc", "-std=c17", "-O2", "-x", "c", "-", "-o", probe],
                       input=unit, text=True, check=True)
        p = subprocess.run([probe], capture_output=True, check=True, timeout=30)
        assert not p.stderr and p.stdout.startswith(expected), p
        requests, peak = map(int, p.stdout[len(expected):].split())
        if i:
            assert requests == 3, p  # List header, list payload, inline bytes result.
        print(driver, "C bytes", len(code), "executable", exe.stat().st_size, "RSS", rss([exe]),
              "requests", requests, "peak", peak)
    samples = [[], []]
    for pair in range(9):
        for i in (pair % 2, 1 - pair % 2):
            samples[i].append(run([binaries[i]], expected))
    before, after = map(stats, samples)
    print("pack", before, after, "warning", slow(before, after))


with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "main.arn"
    cases()
    if len(sys.argv) == 3:
        compare(sys.argv[1:])
