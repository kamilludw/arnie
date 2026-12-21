"""Checked, synchronous C calls on scalar values and borrowed bytes."""
from pathlib import Path
import runpy
import statistics
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
program = """DO IT LEARN IT WELL DATA() bytes
    TALK TO THE HAND "buffer"
    TAKE IT BACK bytes.concat(bytes.fromInt(255), bytes.fromInt(0))

DO IT LEARN IT WELL INDEX() int
    TALK TO THE HAND "index"
    TAKE IT BACK 0

IT'S SHOWTIME
    STAY HERE B, E = ioNativeAt(DATA(), INDEX())
    WHAT IF THIS IS A DREAM E == NO CHANCE
        TALK TO THE HAND B
    STAY HERE X = bytes.concat(bytes.fromInt(0), bytes.fromInt(255))
    STAY HERE N, ERR = ioNativeCount(X, 255)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND N
    TALK TO THE HAND bytes.at(X, 1)
    STAY HERE Z, EMPTY = ioNativeCount(bytes.encode(""), 0)
    WHAT IF THIS IS A DREAM EMPTY == NO CHANCE
        TALK TO THE HAND Z
    STAY HERE S, SIGN = ioNativeSign(-9223372036854775807 - 1)
    WHAT IF THIS IS A DREAM SIGN == NO CHANCE
        TALK TO THE HAND S
"""
invalid = ['ioNativeAt(bytes.encode(""), 0)', "ioNativeAt(X, -1)",
           "ioNativeAt(X, 9223372036854775807)", "ioNativeCount(X, 256)",
           "ioNativeCount(X, -1)"]
for i, call in enumerate(invalid):
    program += f"""    STAY HERE _, BAD{i} = {call}
    WHAT IF THIS IS A DREAM BAD{i} != NO CHANCE
        TALK TO THE HAND BAD{i} == IoError.Argument
"""
expected = "buffer\nindex\n255\n1\n255\n0\n-1\n" + "AFFIRMATIVE\n" * len(invalid)

probe = r"""
#undef main
#include <assert.h>
#include <time.h>
int main(void) {
    for (size_t n=1024; n<=1048576; n*=32) {
        char *data = calloc(n,1);
        assert(data);
        String s = {.bytes=data,.length=n};
        for (int j=0; j<10; ++j) {
            size_t before = arc_allocations;
            clock_t start = clock();
            for (int i=0; i<16777216/(int)n; ++i) {
                data[i%n] = 1;
                IoNative result = ioNativeCount(&s,0);
                assert(!result.r1.present && result.r0 == (int64_t)n-1);
                data[i%n] = 0;
            }
            assert(arc_allocations == before);
            if (j) printf("%zu %.6f\n",n,1000.0*(clock()-start)/CLOCKS_PER_SEC);
        }
        free(data);
    }
}
"""

with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "native.arn"
    path.write_text(program)
    path.write_bytes(subprocess.check_output([compiler, "fmt", path, "--stdout"]))
    subprocess.run([compiler, "fmt", path, "--check"], check=True)
    c = subprocess.check_output([compiler, "emit-c", path], text=True)
    exe = path.with_suffix("")
    cc = ["cc", "-std=c17", "-x", "c", "-", "-o", exe]
    subprocess.run([*cc, "-O1", "-fsanitize=address,undefined", "-fno-sanitize-recover=all"],
                   input=c, text=True, check=True)
    result = subprocess.run([exe], text=True, capture_output=True, check=True)
    assert result.stdout == expected and not result.stderr, result

    for line, code in [
        ('_, _ = ioNativeCount("x", 0)', "E010"),
        ('_, _ = ioNativeAt(bytes.encode("a"))', "E021"),
        ('_, _ = ioNativeSign(1, 2)', "E021"),
        ('_, _ = ioNativeSign(1', "E005"),
        ('N, _ = ioNativeSign(1)\n    TALK TO THE HAND N', "E020"),
        ('N, ERR = ioNativeSign(1)\n    TALK TO THE HAND N', "E010"),
        ('_, _ = ioNativeRetain(bytes.encode("x"))', "E004"),
        ('_, _ = ioNativeSign(bytes.encode("x"))', "E010"),
    ]:
        path.write_text("IT'S SHOWTIME\n    STAY HERE " + line + "\n")
        bad = subprocess.run([compiler, "check", path], capture_output=True, text=True)
        assert bad.returncode == 1 and code in bad.stderr, bad
    path.write_text("""LEARN IT WELL PURE() int
    STAY HERE _, _ = ioNativeSign(0)
    TAKE IT BACK 0

IT'S SHOWTIME
    TALK TO THE HAND PURE()
""")
    bad = subprocess.run([compiler, "check", path], capture_output=True, text=True)
    assert bad.returncode == 1 and "E018" in bad.stderr, bad

    if "--measure" in sys.argv:
        subprocess.run([*cc, "-O2", "-Dmain=app"], input=c + probe, text=True, check=True)
        batches = {}
        for line in subprocess.check_output([exe], text=True).splitlines():
            size, ms = line.split()
            batches.setdefault(size, []).append(float(ms))
        assert len(batches) == 3
        for size, times in batches.items():
            assert len(times) == 9
            print(size, statistics.median(times))

bindings = runpy.run_path("src/bindings.py")
for args, result in [(("retain", "int"), "int"), (("borrow", "int"), "borrow"),
                     (("mutate", "int"), "int"), (("borrow", "int"), "pointer")]:
    try:
        bindings["generate"]("At", args, result)
    except ValueError as error:
        assert "ownership" in str(error)
    else:
        raise AssertionError((args, result))
