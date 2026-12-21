"""Check incremental scalar decoding and optionally time the generated helper."""
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile


def invoke(command, source, error=None):
    path.write_text(source)
    p = subprocess.run([sys.argv[1], *command, path], capture_output=True, text=True)
    if error:
        assert p.returncode == 1 and error in p.stderr, p
    else:
        assert p.returncode == 0 and not p.stderr, p
    return p.stdout


source = """DO IT LEARN IT WELL MARK(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

LEARN IT WELL READ(B: bytes, OFFSET: int, LAST: bool) int
    STAY HERE POINT, USED = bytes . readScalar (B, OFFSET, LAST)
    WHAT IF THIS IS A DREAM POINT != NO CHANCE
        TAKE IT BACK POINT * 10 + USED
    TAKE IT BACK -10 + USED

IT'S SHOWTIME
    STAY HERE P, N = bytes.readScalar(bytes.fromInt(MARK(65)), MARK(0), MARK(1) == 1)
    WHAT IF THIS IS A DREAM P != NO CHANCE
        TALK TO THE HAND P
        TALK TO THE HAND N
"""
expected = [65, 0, 1, 65, 1]


def case(data, offset, last, result):
    global source
    wire = 'bytes.encode("")'
    for byte in data:
        wire = f"bytes.concat({wire}, bytes.fromInt({byte}))"
    flag = "AFFIRMATIVE" if last else "NEGATIVE"
    source += f"    TALK TO THE HAND READ({wire}, {offset}, {flag})\n"
    expected.append(result)


for cp in [0, 127, 128, 2047, 2048, 0xd7ff, 0xe000, 0xfffd, 0xffff, 65536, 0x10ffff]:
    data = chr(cp).encode()
    for cut in range(len(data)):
        case(data[:cut], 0, False, -10)
        case(data[:cut], 0, True, -9 if cut else -10)
    case(data, 0, False, cp * 10 + len(data))
    case(b"x" + data + b"\xff", 1, True, cp * 10 + len(data))
for bad in ["80", "bf", "c080", "c1bf", "c200", "e080", "eda0", "edbfbf",
            "e18041", "f080", "f490", "f5808080", "f0908041", "ff"]:
    for final in [False, True]:
        case(bytes.fromhex(bad), 0, final, -9)
for offset in [-2**63, -1, 1, 2, 2**63-1]:
    case(b"x", offset, True, -10)

probe = r"""
#undef main
#include <assert.h>
#include <time.h>
static double sample(const char *pattern, int width, int cp) {
    static char data[3*1024*1024];
    for (size_t i=0; i<sizeof data; i+=width) memcpy(data+i,pattern,width);
    String s = {.bytes=data,.length=sizeof data};
    clock_t start = clock();
    for (size_t i=0; i<sizeof data;) {
        const ScalarRead r = read_scalar(&s,i,0);
        assert(r.r0.present && r.r0.value == cp && r.r1 == width);
        i += r.r1;
    }
    return 3.0 * CLOCKS_PER_SEC / (clock()-start);
}
int main(void) {
    for (int i=0; i<10; i++) {
        double a, b;
        if (i%2) a = sample("a",1,97);
        b = sample("猫",3,29483);
        if (!(i%2)) a = sample("a",1,97);
        if (i) printf("%.2f %.2f\n",a,b);
    }
}
"""

with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "main.arn"
    canonical = invoke(["fmt", "--stdout"], source)
    assert invoke(["fmt", "--stdout"], canonical) == canonical
    c = invoke(["emit-c"], canonical)
    exe = path.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-O1", "-DARNIE_ARC_STATS",
                    "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "-x", "c", "-", "-o", exe], input=c, text=True, check=True)
    p = subprocess.run([exe], capture_output=True, text=True, timeout=10)
    assert p.returncode == 0 and p.stdout.splitlines() == list(map(str, expected)), p
    assert "live=0 live_bytes=0 " in p.stderr, p
    for binding, error in [
        ('_, _ = bytes.readScalar("", 0, NEGATIVE)', "E010"),
        ('_, _ = bytes.readScalar(B, B, NEGATIVE)', "E010"),
        ('_, _ = bytes.readScalar(B, 0, 1)', "E010"),
        ('_, _ = bytes.readScalar(B, 0)', "E021"),
        ('_, _, _ = bytes.readScalar(B, 0, NEGATIVE)', "E021"),
        ('N, _ = bytes.readScalar(B, 0, NEGATIVE)\n    TALK TO THE HAND N', "E010"),
    ]:
        invoke(["check"], f"""IT'S SHOWTIME
    STAY HERE B = bytes.encode("")
    STAY HERE {binding}
""", error)
    if "--measure" in sys.argv:
        subprocess.run(["cc", "-std=c17", "-O2", "-x", "c", "-", "-o", exe],
                       input="#define main program_main\n"+c+probe, text=True, check=True)
        lines = subprocess.check_output([exe], text=True).splitlines()
        for rates in zip(*(map(float, line.split()) for line in lines)):
            print(rates, statistics.median(rates), "MiB/s")
