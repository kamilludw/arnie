"""Compare both native conversions with independent signed integer fixtures."""
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
low, high = -(2**63), 2**63-1


def digits(n, base):
    result = ""
    magnitude = abs(n)
    while magnitude:
        magnitude, remainder = divmod(magnitude, base)
        result = "0123456789abcdefghijklmnopqrstuvwxyz"[remainder] + result
    return ("-" if n < 0 else "") + (result or "0")


program = """LEARN IT WELL CONVERT(S: string, B: int) int?
    TAKE IT BACK int.parseBase(S, B)

DO IT LEARN IT WELL TRACE(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

DO IT LEARN IT WELL ROUND_TRIP(S: string, B: int) void
    STAY HERE N = CONVERT(S, B)
    WHAT IF THIS IS A DREAM N != NO CHANCE
        TALK TO THE HAND N
        STAY HERE T = string.fromIntBase(N, B)
        WHAT IF THIS IS A DREAM T != NO CHANCE
            TALK TO THE HAND T
            STAY HERE AGAIN = int.parseBase(T, B)
            WHAT IF THIS IS A DREAM AGAIN != NO CHANCE
                TALK TO THE HAND AGAIN
    TAKE IT BACK

IT'S SHOWTIME
    STAY HERE A = string.fromIntBase(TRACE(42), TRACE(16))
    WHAT IF THIS IS A DREAM A != NO CHANCE
        TALK TO THE HAND A
"""
expected = ["42", "16", "2a"]
for base in range(2, 37):
    for n in (low, high, -123456789, 0, 42):
        canonical = digits(n, base)
        source = ("-" if n <= 0 else "") + "000" + canonical.lstrip("-").upper()
        assert int(source, base) == n
        program += f'    ROUND_TRIP("{source}", {base})\n'
        expected.extend((str(n), canonical, str(n)))
    for n in (low - 1, high + 1):
        program += f'    TALK TO THE HAND int.parseBase("{digits(n, base)}", {base}) == NO CHANCE\n'
        expected.append("AFFIRMATIVE")
for s in ("", "-", "+", "+1", " 1", "1 ", "1_2", "1g", "0x12", "９"):
    program += f'    TALK TO THE HAND int.parseBase("{s}", 16) == NO CHANCE\n'
    expected.append("AFFIRMATIVE")
for base in (-1, 0, 1, 37, high):
    program += f'    TALK TO THE HAND int.parseBase("1", {base}) == NO CHANCE\n'
    program += f'    TALK TO THE HAND string.fromIntBase(1, {base}) == NO CHANCE\n'
    expected.extend(["AFFIRMATIVE"] * 2)

with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "bases.arn"
    path.write_text(program)
    formatted = subprocess.check_output([compiler, "fmt", path, "--stdout"])
    path.write_bytes(formatted)
    subprocess.run([compiler, "fmt", path, "--check"], check=True)
    c = subprocess.check_output([compiler, "emit-c", path], text=True)
    executable = path.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-O1", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", "-x", "c", "-", "-o", executable],
                   input=c, text=True, check=True)
    run = subprocess.run([executable], capture_output=True, check=True, text=True)
    assert not run.stderr and run.stdout.splitlines() == expected, run
    for expression, message in [
        ('int.parseBase("1")', "E021: missing built-in argument"),
        ('int.parseBase(1, 2)', "E010: expected string"),
        ('int.parseBase("1", "2")', "E010: expected int"),
        ('string.fromIntBase("1", 2)', "E010: expected int"),
        ('string.fromIntBase(1, "2")', "E010: expected int"),
        ('int.parseBase("1", 2) + 1', "E010: check against NO CHANCE"),
        ('string.length(string.fromIntBase(1, 2))', "E010: check against NO CHANCE"),
    ]:
        path.write_text(f"IT'S SHOWTIME\n    STAY HERE _ = {expression}\n")
        bad = subprocess.run([compiler, "check", path], capture_output=True, text=True)
        assert bad.returncode == 1 and message in bad.stderr, bad

    if "--measure" in sys.argv:
        probe = r"""
#undef main
#include <time.h>
#include <assert.h>
int main(void) {
    const int bases[] = {2, 10, 16};
    for (int round=0; round<10; ++round) {
        for (int k=0; k<3; ++k) {
            int b = bases[(k+round)%3];
            clock_t start = clock();
            for (int i=0; i<200000; ++i) {
                int64_t n = (i & 1) ? INT64_MAX-i : INT64_MIN+i;
                OptString s = from_int_base(n,b,1,1,0,0);
                assert(s.present);
                OptInt parsed = parse_base(s.value,b);
                assert(parsed.present && parsed.value == n);
                arc(s.value,0);
            }
            if (round) printf("%d %.3f\n",b,0.2*CLOCKS_PER_SEC/(clock()-start));
        }
    }
}
"""
        subprocess.run(["cc", "-std=c17", "-O2", "-x", "c", "-", "-o", executable],
                       input="#define main program_main\n"+c+probe, text=True, check=True)
        rates = {2: [], 10: [], 16: []}
        for line in subprocess.check_output([executable], text=True).splitlines():
            b, rate = line.split()
            rates[int(b)].append(float(rate))
        for base, samples in rates.items():
            assert len(samples) == 9
            print(base, samples, statistics.median(samples))
