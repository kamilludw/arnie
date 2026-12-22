"""Exercise native composition against exact straight-alpha fractions."""
from fractions import Fraction
from pathlib import Path
import random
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


program = r"""DO IT LEARN IT WELL MARK(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

DO IT LEARN IT WELL IMAGE(I: bytes, N: int) bytes
    TALK TO THE HAND N
    TAKE IT BACK I

LEARN IT WELL KEEP(I: bytes) bytes?
    TAKE IT BACK bytes . rasterOver ( I, I, -1, 0 )

IT'S SHOWTIME
    STAY HERE I = bytes.raster(bytes.encode("RGB@"), 1, 1, 4)
    WHAT IF THIS IS A DREAM I != NO CHANCE
        STAY HERE R = bytes.rasterOver(IMAGE(I, 1), IMAGE(I, 2), MARK(0), MARK(0))
        WHAT IF THIS IS A DREAM R != NO CHANCE
            TALK TO THE HAND bytes.at(R, 7)
        STAY HERE SAME = KEEP(I)
        WHAT IF THIS IS A DREAM SAME != NO CHANCE
            TALK TO THE HAND bytes.at(SAME, 7)
        STAY HERE BAD = bytes.slice(I, 0, 7)
        TALK TO THE HAND bytes.rasterOver(BAD, I, 0, 0) == NO CHANCE
        TALK TO THE HAND bytes.rasterOver(I, BAD, 99, 0) == NO CHANCE
"""


def pixel(dst, src):
    a, b = Fraction(src[3], 255), Fraction(dst[3], 255)
    opacity = a + (1-a)*b
    if not opacity:
        return dst
    rgb = [(a*s + (1-a)*b*d)/opacity for s, d in zip(src[:3], dst)]
    return bytes(int(v + Fraction(1, 2)) for v in [*rgb, 255*opacity])


def oracle(dst, src, x, y):
    w, h = dst[1], dst[3]
    result = bytearray(dst)
    for j in range(h):
        for i in range(w):
            if 0 <= i-x < src[1] and 0 <= j-y < src[3]:
                d = 4 + 4*(j*w+i)
                s = 4 + 4*((j-y)*src[1]+i-x)
                result[d:d+4] = pixel(dst[d:d+4], src[s:s+4])
    return result


rng = random.Random(952)


def frame(w, h):
    return bytes([0, w, 0, h]) + b"".join(
        bytes([rng.randrange(256) for _ in range(3)] + [a])
        for a in ([0, 255, 1, 254, 127, 128, 64] * (w*h))[:w*h])


def literal(data):
    return '"' + ''.join(f'\\{b:03o}' for b in data) + '"'


instrument = """
static int allocations;
static void *count_alloc(size_t n) {
    ++allocations;
    return malloc(n);
}
#define malloc count_alloc
"""
probe = r"""
#undef main
#include <assert.h>
#include <time.h>
static void check(const char *d, const char *s, int64_t x, int64_t y, const char *want) {
    char db[1024], sb[1024];
    String dst = {.bytes=db,.length=4+4*d[1]*d[3]};
    String src = {.bytes=sb,.length=4+4*s[1]*s[3]};
    memcpy(db,d,dst.length);
    memcpy(sb,s,src.length);
    OptBytes r = raster_over(&dst,src.length==dst.length && !memcmp(s,d,src.length) ? &dst : &src,x,y,1,1,0,0);
    assert(r.present && r.value->length==dst.length);
    assert(!memcmp(r.value->bytes,want,dst.length));
    assert(!memcmp(db,d,dst.length) && !memcmp(sb,s,src.length));
    arc(r.value,0);
    assert(!arc_live);
}
static void measure(int n, int x) {
    static char data[1024*1024*4];
    memset(data,128,sizeof data);
    String raw = {.bytes=data,.length=sizeof data};
    String *d = raster(&raw,1024,1024,4096,1,1,0,0).value;
    String *s = raster(&raw,n,n,4*n,1,1,0,0).value;
    for (int i=0; i<6; ++i) {
        allocations=0;
        clock_t before = clock();
        OptBytes r = raster_over(d,s,x,0,1,1,0,0);
        double ms = (clock()-before)*1000.0/CLOCKS_PER_SEC;
        assert(r.present && allocations==(x==0));
        assert(r.value->length==d->length);
        const unsigned char *p = (const unsigned char *)r.value->bytes;
        for (int j=0; j<1024*1024; ++j,p+=4) {
            assert(p[4]==128 && p[5]==128 && p[6]==128);
            assert(p[7]==(x==0 && j%1024<n && j/1024<n ? 192 : 128));
        }
        if (i) printf("%d %d %d %.6f\n",n,x,allocations,ms);
        arc(r.value,0);
    }
    arc(d,0);
    arc(s,0);
    assert(!arc_live);
}
int main(void) {
"""
dst, src = frame(11, 9), frame(8, 7)
for other in [src, dst]:
    for x, y in [(0, 0), (-2, -3), (2, 1), (10, 8), (-8, 0), (0, 9),
                 (-2**63, 0), (0, 2**63-1)]:
        want = oracle(dst, other, x, y)
        arg = 'INT64_MIN' if x == -2**63 else str(x)
        probe += f'check({literal(dst)},{literal(other)},{arg},{y},{literal(want)});\n'
probe += """
#ifdef MEASURE
    measure(8,0);
    measure(1024,0);
    measure(8,1024);
#endif
}
"""

with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "main.arn"
    canonical = invoke(["fmt", "--stdout"], program)
    assert invoke(["fmt", "--stdout"], canonical) == canonical
    c = invoke(["emit-c"], canonical)
    exe = path.with_suffix("")
    cc = ["cc", "-std=c17", "-x", "c", "-", "-o", exe]
    sanitize = ["-O1", "-fsanitize=address,undefined", "-fno-sanitize-recover=all"]
    subprocess.run(cc+sanitize+["-DARNIE_ARC_STATS"], input=c, text=True, check=True)
    p = subprocess.run([exe], capture_output=True, text=True, timeout=10)
    assert p.returncode == 0 and p.stdout.splitlines() == "1 2 0 0 112 64 AFFIRMATIVE AFFIRMATIVE".split(), p
    assert "live=0 live_bytes=0 " in p.stderr, p
    for args, error in [('1, I, 0, 0', 'E010'), ('I, 1, 0, 0', 'E010'),
                        ('I, I, "", 0', 'E010'), ('I, I, 0, I', 'E010'),
                        ('I, I, 0', 'E021'), ('I, I, 0, 0', 'check against NO CHANCE')]:
        invoke(["check"], f"""IT'S SHOWTIME
    STAY HERE I = bytes.encode("")
    TALK TO THE HAND bytes.length(bytes.rasterOver({args}))
""", error)
    offset = c.index("typedef struct String String;")
    unit = "#define main program_main\n"+c[:offset]+instrument+c[offset:]+probe
    subprocess.run(cc+sanitize, input=unit, text=True, check=True)
    subprocess.run([exe], timeout=10, check=True)
    if "--measure" in sys.argv:
        subprocess.run(cc+["-O2", "-DMEASURE"], input=unit, text=True, check=True)
        samples = {}
        for line in subprocess.check_output([exe], timeout=10, text=True).splitlines():
            label, ms = line.rsplit(" ", 1)
            samples.setdefault(label, []).append(float(ms))
        for label, times in samples.items():
            print(label, statistics.median(times))
