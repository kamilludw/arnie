"""Compare verified emission to bootstrap output including ARC and failures."""
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
reference = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else compiler
entry = "IT'S SHOWTIME\n    TALK TO THE HAND "
sources = [Path(f"examples/{name}.arn").read_text() for name in ("ownership", "optimized")]
sources += [entry + expr + "\n" for expr in (
    "0009 + 2", "-9223372036854775808", "-1.5 * 2.0", ' "é\\t" != "x"',
    "3 % 2")]
sources += ["LEARN IT WELL div(n: int) int\n    TAKE IT BACK 1 / n\n\n" + entry + expr + "\n"
            for expr in ("NEGATIVE && (div(0) == 1)", "div(0)")]
sources += ["""LEARN IT WELL add(x: int, y: int) int
    TAKE IT BACK x + y

LEARN IT WELL bad(n: int) int
    TAKE IT BACK 1 / n

IT'S SHOWTIME
    LIQUID METAL n = 9223372036854775807
    TALK TO THE HAND add(n + 1, bad(0))
""", """IT'S SHOWTIME
    LIQUID METAL n = 0
    REPEAT n < 4
        n += 1
        WHAT IF THIS IS A DREAM n == 1 || (n == 2 && AFFIRMATIVE)
            GO ON
        TALK TO THE HAND n
        ABORT MISSION
"""]
sources += [entry + f"{fn}(4)\n\nLEARN IT WELL {fn}(x: int) int\n    TAKE IT BACK x + x\n"
            for fn in ("double", "entry")]
with tempfile.TemporaryDirectory() as d:
    p = Path(d) / "test.arn"
    def execute(exe, mode, level):
        code = subprocess.run([exe, mode, p], capture_output=True, check=True)
        assert not code.stderr
        binary = p.with_suffix("")
        flags = ["-Werror=unused-function"] if mode == "emit-ir" else []
        subprocess.run(["cc", "-std=c17", level, "-DARNIE_ARC_STATS", *flags, "-x", "c",
                        "-", "-o", binary], input=code.stdout, check=True)
        r = subprocess.run([binary], capture_output=True, timeout=5)
        assert r.returncode in (0, 1)
        return r.returncode, r.stdout, r.stderr

    for source in sources:
        p.write_text(source)
        want = execute(reference, "emit-c", "-O0")
        got = execute(compiler, "emit-ir", "-O2")
        assert got == want, (source, want, got)
    for expr in ("1 + NEGATIVE", "(", "1 / 0", "NEGATIVE && (1 / 0 == 1)"):
        p.write_text(entry + expr + "\n")
        for exe, mode in ((reference, "emit-c"), (compiler, "emit-ir")):
            r = subprocess.run([exe, mode, p], capture_output=True)
            assert r.returncode == 1 and not r.stdout and r.stderr
            if mode == "emit-c":
                expected = r.stderr
            else:
                assert r.stderr == expected
