"""Ordered form fields, ownership and optional results in both native builds."""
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


source = """DO IT LEARN IT WELL MARK(S: string) string
    TALK TO THE HAND S
    TAKE IT BACK string.concat("", S)

LEARN IT WELL PACK(F: [string]) string
    STAY HERE Q = string . formEncode ( F )
    WHAT IF THIS IS A DREAM Q != NO CHANCE
        TAKE IT BACK Q
    TAKE IT BACK "bad"

IT'S SHOWTIME
    TALK TO THE HAND PACK(["?", MARK("a+"), MARK("b c")])
    TALK TO THE HAND PACK(string . formDecode ( MARK("a=+%2b") ))
    TALK TO THE HAND PACK([])
    TALK TO THE HAND PACK(["?", "odd"])
    TALK TO THE HAND PACK(["x", "a", "b"])
    TALK TO THE HAND string.queryEncode(" +")
    STAY HERE PLUS = string.queryDecode("+")
    WHAT IF THIS IS A DREAM PLUS != NO CHANCE
        TALK TO THE HAND PLUS
"""
expected = ["a+", "b c", "?a%2B=b+c", "a=+%2b", "a=+%2B", "bad", "bad", "bad", "%20%2B", "+"]
for i, (raw, fields, canonical) in enumerate([
    ("", "", ""), ("?", "?", "?"), ("&&", "", ""),
    ("?b=&a&b=two&&=", "?|b||a||b|two||", "?b=&a=&b=two&="),
    ("a+=%26%3d=x+%2B", "|a |&==x +", "a+=%26%3D%3Dx+%2B"),
    ("é=%00%2520~", "|é|\0%20~", "%C3%A9=%00%2520~"),
]):
    source += f'''    STAY HERE F{i} = string.formDecode("{raw}")
    TALK TO THE HAND string.join(F{i}, "|")
    TALK TO THE HAND PACK(F{i})
'''
    expected.extend([fields, canonical])
for bad in ["%", "a=%2", "ok=1&b=%gg", "%FF=x", "x=%C0%80", "a=1;b=2", "x=%ED%A0%80"]:
    source += f'    TALK TO THE HAND list.length(string.formDecode("{bad}"))\n'
    expected.append("0")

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
    assert p.returncode == 0 and p.stdout.splitlines() == expected, p
    assert "live=0 live_bytes=0 " in p.stderr, p
    for expr, error in [
        ("string.formDecode(1)", "E010"),
        ("string.formEncode(1)", "E010"),
        ("string.formDecode()", "E021"),
        ('string.formDecode(string.formEncode(["?"]))', "E010"),
    ]:
        invoke(["check"], "IT'S SHOWTIME\n    STAY HERE _ = " + expr + "\n", error)
    example = Path("examples/network/forms.arn").read_text()
    assert invoke(["fmt", "--stdout"], example) == example
    assert invoke(["run"], example) == Path("tests/output/forms.txt").read_text()

    probe = """
#undef main
#include <assert.h>
#include <time.h>
int main(void) {
    const char field[] = "&tag=a+%2B";
    size_t width = sizeof field-1;
    for (size_t n=8192; n<=32768; n*=2) {
        char *buf = malloc(n*width);
        assert(buf);
        for (size_t i=0; i<n; i++) memcpy(buf+i*width,field,width);
        buf[0] = '?';
        String raw = {.bytes=buf,.length=n*width};
        for (int round=0; round<10; round++) {
            clock_t start = clock();
            List f = form_decode(&raw,1,1,0,0);
            assert(f.length == (int64_t)(2*n+1));
            OptString s = form_encode(f,1,1,0,0);
            assert(s.present && s.value->length == raw.length);
            assert(!memcmp(s.value->bytes,buf,raw.length));
            arcList(f,0);
            arc(s.value,0);
            assert(!arc_live);
            if (round) printf("%zu %.3f%c",n,1000.0*(clock()-start)/CLOCKS_PER_SEC,10);
        }
        free(buf);
    }
}
"""
    subprocess.run(["cc", "-std=c17", "-O2", "-x", "c", "-", "-o", exe],
                   input="#define main program_main\n"+c+probe, text=True, check=True)
    lines = subprocess.check_output([exe], timeout=20, text=True).splitlines()
    for n in (8192, 16384, 32768):
        times = [float(t) for count, t in map(str.split, lines) if int(count) == n]
        assert len(times) == 9
        if "--measure" in sys.argv:
            print(n, times, statistics.median(times), "ms")
