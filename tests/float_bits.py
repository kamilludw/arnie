"""Compare both directions independently, keeping NaNs out of Python float arithmetic."""
from pathlib import Path
import random
import struct
import subprocess
import sys
import tempfile

source = """LEARN IT WELL BITS(X: float) int
    TAKE IT BACK float . toBits (X)

LEARN IT WELL VALUE(N: int) float
    TAKE IT BACK float . fromBits (N)

DO IT LEARN IT WELL MARK(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

IT'S SHOWTIME
    TALK TO THE HAND BITS(1.0)
    TALK TO THE HAND VALUE(4602678819172646912)
    TALK TO THE HAND BITS(VALUE(MARK(7))) + BITS(VALUE(MARK(2)))
"""
expected = "4607182418800017408\n0.5\n7\n2\n9\n"

# Feed raw double storage and signed decimal input independently to the two
# pure functions emitted above. No floating-point comparisons or casts.
probe = r"""
#include <assert.h>
#include <inttypes.h>
static void probe(void) {
    double x;
    int64_t n;
    while (fread(&x,sizeof x,1,stdin) == 1) {
        assert(scanf("%" SCNd64, &n) == 1 && getchar() == '\n');
        printf("%" PRId64 "\n",fn0(x));
        double y = fn1(n);
        assert(fwrite(&y,sizeof y,1,stdout) == 1);
    }
}
"""

# Include both zeros, subnormal and normal boundaries, infinities, signaling
# and quiet NaNs with different payloads, and both signed integer extrema.
edges = [0, 1, 2**52-1, 2**52, 0x3ff0000000000000, 0x7fefffffffffffff,
         0x7ff0000000000000, 0x7ff0000000000001, 0x7ff7ffffffffffff,
         0x7ff8000000000000, 0x7ff8000000000042, 0x7fffffffffffffff]
words = [x | sign for x in edges for sign in (0, 1 << 63)]
rng = random.Random(9953)
words.extend(rng.getrandbits(64) for _ in range(4096))
inputs, outputs = bytearray(), bytearray()


def decimal(raw):
    return ("%d\n" % struct.unpack("=q", raw)[0]).encode()


for word, other in zip(words, reversed(words)):
    raw = struct.pack("=Q", word)
    bits = struct.pack("=Q", other)
    inputs.extend(raw + decimal(bits))
    outputs.extend(decimal(raw) + bits)

with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "main.arn"
    exe = path.with_suffix("")

    def driver(command, *args, error=None):
        p = subprocess.run([sys.argv[1], command, path, *args], capture_output=True, text=True)
        if error:
            assert p.returncode == 1 and error in p.stderr and not p.stdout, p
        else:
            assert p.returncode == 0 and not p.stderr, p
        return p.stdout

    path.write_text(source)
    assert driver("run") == expected
    path.write_text(driver("fmt", "--stdout"))
    driver("fmt", "--check")
    assert driver("fmt", "--stdout") == path.read_text()
    driver("build", "-o", exe, "--release")
    assert subprocess.check_output([exe], text=True) == expected
    c = driver("emit-c")
    entry = "int main(void){"
    assert entry in c
    path.with_suffix(".c").write_text(c.replace(entry, probe + entry + "\nprobe();"))
    for opt in ("-O0", "-O2"):
        subprocess.run(["cc", "-std=c17", opt, "-DARNIE_ARC_STATS",
                        "-fsanitize=address,undefined", "-fno-sanitize-recover=all", path.with_suffix(".c"),
                        "-o", exe, "-lm"], check=True)
        p = subprocess.run([exe], input=inputs, capture_output=True)
        assert p.returncode == 0 and b" live=0 live_bytes=0 " in p.stderr, p.stderr
        assert p.stdout == outputs + expected.encode(), opt

    for name, valid, wrong in [("toBits", "1.0", "1"), ("fromBits", "1", "1.0")]:
        call = f"float.{name}"
        optional = 'float.parse("1")' if name == "toBits" else 'int.parse("1")'
        for args, code in [(optional, "E010: check against NO CHANCE"),
                           (wrong, "E010"), ('"1"', "E010"), ("", "E021"),
                           (f"{valid}, {valid}", "E021")]:
            path.write_text(f"IT'S SHOWTIME\n    TALK TO THE HAND {call}({args})\n")
            driver("check", error=code)
        path.write_text(f"IT'S SHOWTIME\n    {call}({valid})\n")
        driver("check", error="E020")

        # Either call alone must select the required native runtime code.
        path.write_text(f"IT'S SHOWTIME\n    TALK TO THE HAND {call}({valid})\n")
        assert driver("run") == ("4607182418800017408\n" if name == "toBits" else "4.9406564584124654e-324\n")
