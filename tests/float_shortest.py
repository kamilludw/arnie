"""Check native decimal output against Python's shortest binary64 representation."""
import math
from pathlib import Path
import random
import struct
import subprocess
import sys
import tempfile

source = """LEARN IT WELL SHOW(X: float) string
    TAKE IT BACK string . fromFloatShortest (X)

DO IT LEARN IT WELL MARK(X: float) float
    TALK TO THE HAND X
    TAKE IT BACK X

IT'S SHOWTIME
    STAY HERE X = 0.3
    TALK TO THE HAND string.concat(SHOW(MARK(X)), SHOW(MARK(-0.0)))
    TALK TO THE HAND string.fromFloat(X)
    TALK TO THE HAND "{X}"
"""
expected = ["0.29999999999999999", "-0", "0.3-0", "0.29999999999999999", "0.29999999999999999"]

# The two exact quarters are halfway between adjacent shortest decimals.
values = [0.0, -0.0, 0.3, 562949953421312.25, 562949953421312.75,
          math.inf, -math.inf, math.nan, -math.nan, sys.float_info.max]
for x in ([math.ldexp(1.0, n) for n in range(-1074, 1024)] +
          [float(f"1e{n}") for n in range(-323, 309)]):
    for y in (math.nextafter(x, 0), x, math.nextafter(x, math.inf)):
        values.extend([y, -y])
rng = random.Random(9952)
values.extend(struct.unpack("d", struct.pack("Q", rng.getrandbits(64)))[0] for _ in range(4096))

probe = r"""
#include <assert.h>
static void probe(void) {
    int french = setlocale(LC_NUMERIC,"fr_FR.UTF-8") != NULL;
#ifdef __APPLE__
    assert(french);
#endif
    double x;
    while (fread(&x,sizeof x,1,stdin) == 1) {
        String *s = from_float_shortest(x,1,1,0,0);
        OptFloat back = parse_float(s);
        assert(isfinite(x) ? back.present && !memcmp(&back.value,&x,sizeof x) : !back.present);
        assert(fwrite(s->bytes,1,s->length,stdout) == s->length);
        putchar('\n');
        arc(s,0);
    }
    if (french) assert(*localeconv()->decimal_point == ',');
    assert(setlocale(LC_NUMERIC,"C"));
}
"""

with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "main.arn"

    def driver(command, *args, error=None):
        p = subprocess.run([sys.argv[1], command, path, *args], capture_output=True, text=True)
        if error:
            assert p.returncode == 1 and error in p.stderr, p
        else:
            assert p.returncode == 0 and not p.stderr, p
        return p.stdout

    path.write_text(source)
    assert driver("run").splitlines() == expected
    path.write_text(driver("fmt", "--stdout"))
    driver("fmt", "--check")
    assert driver("run").splitlines() == expected
    c = driver("emit-c")
    entry = "int main(void){"
    assert entry in c
    path.with_suffix(".c").write_text(c.replace(entry, probe + entry + "\nprobe();"))
    exe = path.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-DARNIE_ARC_STATS", path.with_suffix(".c"),
                    "-o", exe, "-lm"], check=True)
    p = subprocess.run([exe], input=struct.pack(f"{len(values)}d", *values), capture_output=True)
    assert p.returncode == 0 and b" live=0 live_bytes=0 " in p.stderr, p.stderr
    lines = p.stdout.decode("ascii").splitlines()
    assert len(lines) == len(values) + len(expected) and lines[len(values):] == expected
    for x, s in zip(values, lines):
        assert s == repr(x).removesuffix(".0"), (x.hex(), repr(x), s)
        if math.isfinite(x):
            assert float(s).hex() == x.hex(), (x, s)

    for args, error in [('1', 'E010'), ('"1"', 'E010'), ('', 'E021'), ('0.0, 1.0', 'E021')]:
        path.write_text(f"IT'S SHOWTIME\n    TALK TO THE HAND string.fromFloatShortest({args})\n")
        driver("check", error=error)
