"""Exercise both the native scalar initializer and normal expression lowering."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile


compiler = Path(sys.argv[1]).resolve()


def run(*args):
    result = subprocess.run(args, capture_output=True, timeout=60)
    assert result.returncode == 0 and not result.stderr, result
    return result.stdout


def reject(source, code, start, width=0):
    path.write_text(source)
    result = subprocess.run([compiler, "check", path, "--json"], capture_output=True, timeout=30)
    assert result.returncode == 1 and not result.stdout, result
    checked = subprocess.run([compiler, "check", path], capture_output=True, timeout=30)
    emitted = subprocess.run([compiler, "emit-c", path], capture_output=True, timeout=30)
    assert emitted.returncode == checked.returncode == 1 and not emitted.stdout, emitted
    assert emitted.stderr == checked.stderr, emitted
    error = json.loads(result.stderr)
    assert (error["version"], error["code"], error["start"], error["end"]) == (
        2, code, start, start + width), error


with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "main.arn"
    prefix = "IT'S SHOWTIME\n    TALK TO THE HAND [" + "1, " * 64
    for item, code, width in [("NEGATIVE", "E010", 8), ("UNKNOWN", "E007", 7),
                              ("", "E004", 0), ("9223372036854775808", "E011", 0),
                              ("-9223372036854775809", "E011", 0), ("1 / 0", "E012", 0)]:
        reject(prefix + item + "][0]\n", code, len(prefix) + (0 if width else len(item)), width)
    nested = "IT'S SHOWTIME\n    TALK TO THE HAND " + "(" * 127 + "["
    reject(nested + ", ".join(["1"] * 64) + "][0]" + ")" * 127 + "\n", "E008", len(nested))
    effects = """DO IT LEARN IT WELL MARK(X: int) int
    TALK TO THE HAND X
    TAKE IT BACK X

"""
    mixed = "1, " * 64 + "MARK(7), MARK(8) + 1"
    pure = effects + f"LEARN IT WELL VALUES() [int]\n    TAKE IT BACK [{mixed}]\n\n" + (
        "IT'S SHOWTIME\n    TALK TO THE HAND VALUES()[64]\n")
    reject(pure, "E018", pure.index("MARK(7)"), len("MARK("))
    integers = ["-9223372036854775808", "9223372036854775807", "-0", "009"] * 16
    flags = ["AFFIRMATIVE", "NEGATIVE"] * 32
    floats = ["-0.0", "1.25", "0.5", "-1.75"] * 16
    path.write_text(effects + f"""LEARN IT WELL VALUES() [int]
    TAKE IT BACK [{', '.join(integers)}]

IT'S SHOWTIME
    LIQUID METAL XS = VALUES()
    STAY HERE OLD = XS
    XS = list.put(XS, 0, 42)
    XS = list.append(XS, 99)
    TALK TO THE HAND OLD[0]
    TALK TO THE HAND XS[0]
    TALK TO THE HAND XS[1]
    TALK TO THE HAND XS[2]
    TALK TO THE HAND XS[3]
    TALK TO THE HAND XS[64]
    TALK TO THE HAND list.length(OLD)
    TALK TO THE HAND VALUES()[0]
    TALK TO THE HAND [{', '.join(flags)}][62]
    TALK TO THE HAND [{', '.join(floats)}][63]
    TALK TO THE HAND [{mixed}][65]
""")
    formatted = run(compiler, "fmt", path, "--stdout")
    path.write_bytes(formatted)
    run(compiler, "fmt", path, "--check")
    c = run(compiler, "emit-c", path)
    assert c == run(compiler, "emit-c", path)
    # Count list storage and headers, which are outside the string ARC counters.
    unit = path.with_suffix(".c")
    unit.write_bytes(b"""#include <stdlib.h>
static long live;
static void *allocate(size_t n) { ++live; return malloc(n); }
static void dispose(void *p) { if (p) --live; free(p); }
#define malloc allocate
#define free dispose
#define main generated_main
""" + c + b"""
#undef main
int main(void) { int status = generated_main(); return status || live != 0; }
""")
    exe = path.with_suffix("")
    run("cc", "-std=c17", "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
        unit, "-o", exe)
    assert run(exe) == (b"-9223372036854775808\n42\n9223372036854775807\n0\n9\n99\n64\n"
                        b"-9223372036854775808\nAFFIRMATIVE\n-1.75\n7\n8\n9\n")
    unoptimized = []
    for values in (integers, flags, floats):
        path.write_text("IT'S SHOWTIME\n    TALK TO THE HAND [" + ", ".join(values) + "][0]\n")
        if b" = list_append(v" in run(compiler, "emit-c", path):
            unoptimized.append(values[0])
    assert not unoptimized, unoptimized
