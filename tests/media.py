"""Native MIME round trips, guarded errors, ownership and bounded rejection."""
from pathlib import Path
import json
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
    STAY HERE Q = string . formatMediaType ( F )
    WHAT IF THIS IS A DREAM Q != NO CHANCE
        TAKE IT BACK Q
    TAKE IT BACK "bad"

IT'S SHOWTIME
    TALK TO THE HAND PACK([MARK("A/B"), MARK("Z"), MARK("1"), "a", ""])
    TALK TO THE HAND PACK(string . parseMediaType ( MARK("A/B") ))
"""
expected = ["A/B", "Z", "1", 'a/b; a=""; z=1', "A/B", "a/b"]

def literal(s):
    return json.dumps(s, ensure_ascii=False).replace("\\u0000", "\\0")

for i, (raw, fields, packed) in enumerate([
    (" Text/PLAIN\t; Charset = UTF-8 \t", "text/plain|charset|UTF-8", "text/plain; charset=UTF-8"),
    ('A/B; z="x;y=\\"\\\\,"; A=""', 'a/b|a||z|x;y="\\,', 'a/b; a=""; z="x;y=\\"\\\\,"'),
    ('application/X+JSON; Q="a%2F"; b="a b"', "application/x+json|b|a b|q|a%2F",
     'application/x+json; b="a b"; q=a%2F'),
]):
    source += f'''    STAY HERE F{i} = string.parseMediaType({literal(raw)})
    TALK TO THE HAND string.join(F{i}, "|")
    TALK TO THE HAND PACK(F{i})
    TALK TO THE HAND PACK(string.parseMediaType(PACK(F{i})))
'''
    expected.extend([fields, packed, packed])
for bad in ["", "text", "/b", "a/", "a/b/c", "x /y", "x/(y)", "x/y;", "a/b; p",
            "a/b; a=", 'a/b; a="', 'a/b; a="x"y', 'a/b; a="x\\', 'a/b; a="\\q"',
            "a/b; a=x; A=y", "a/b\0", 'a/b; x="a\0b"', "a/b; p*=utf-8''x", "a/b; p*0=x", "a/b; a=x\ry",
            'a/b; p="x\ny"', 'a/b; p="é"', 'a/b; p="x\ty"', "x/y; a=b,c"]:
    source += f'    TALK TO THE HAND list.length(string.parseMediaType({literal(bad)}))\n'
    expected.append("0")
for fields in [[], ["a"], ["a/b", "x"], ["a/b", "A", "1", "a", "1"],
               ["a/b", "x*", "y"], ["a/b", "a b", "v"], ["a/b", "x", "\n"],
               ["a/b", "x", "é"], ["a/b", "x", "\0"], ["a/b; x=y"], ["a/b", "", "v"]]:
    source += f'    TALK TO THE HAND PACK({literal(fields)})\n'
    expected.append("bad")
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
        ("string.parseMediaType(1)", "E010"),
        ("string.formatMediaType(1)", "E010"),
        ("string.parseMediaType()", "E021"),
        ('string.parseMediaType(string.formatMediaType(["?"]))', "E010"),
    ]:
        invoke(["check"], "IT'S SHOWTIME\n    STAY HERE _ = " + expr + "\n", error)
    example = Path("examples/network/media.arn").read_text()
    assert invoke(["fmt", "--stdout"], example) == example
    assert invoke(["run"], example) == Path("tests/output/media.txt").read_text()

    probe = """
#undef main
#include <assert.h>
#include <time.h>
int main(void) {
    char buf[65536];
    String s = {.bytes=buf};
    for (int count=64; count<=65; count++) {
        size_t n = sprintf(buf,"x/y");
        for (int i=count; i; i--) n += sprintf(buf+n,"; p%d=z",i);
        s.length = n;
        List fields = media_parse(&s,1,1,0,0);
        assert(fields.length == (count==64 ? 129 : 0));
        arcList(fields,0);
    }
    memcpy(buf,"x/y; p=",7);
    memset(buf+7,'a',sizeof buf-7);
    for (size_t n=16384; n<=16385; n++) {
        s.length = n;
        List fields = media_parse(&s,1,1,0,0);
        assert(fields.length == (n==16384 ? 3 : 0));
        if (fields.length) {
            OptString out = media_format(fields,1,1,0,0);
            assert(out.present && out.value->length==n && !memcmp(out.value->bytes,buf,n));
            arc(out.value,0);
        }
        arcList(fields,0);
    }
    // Omitting the separator space lets a too-long canonical form fit.
    memcpy(buf,"x/y;p=a",7);
    s.length = 16384;
    assert(!media_parse(&s,1,1,0,0).length);
    s.length--;
    List edge = media_parse(&s,1,1,0,0);
    assert(edge.length==3);
    String **items = (String **)edge.store->items;
    String *saved = items[2];
    String over = {.bytes=buf+6,.length=16384-6};
    items[2] = &over;
    assert(!media_format(edge,1,1,0,0).present);
    items[2] = saved;
    arcList(edge,0);
    for (size_t n=4096; n<=65536; n*=2) {
        memcpy(buf,"x/y",3);
        for (size_t i=3; i+10<n; i+=10) sprintf(buf+i,"; p%05zu=z",i);
        buf[n-1] = 0;
        s.length = n;
        clock_t start = clock();
        for (int i=0; i<1000; i++) assert(!media_parse(&s,1,1,0,0).length);
        printf("%zu %.3f%c",n,1000.0*(clock()-start)/CLOCKS_PER_SEC,10);
    }
    assert(!arc_live);
}
"""
    subprocess.run(["cc", "-std=c17", "-O2", "-x", "c", "-", "-o", exe],
                   input="#define main program_main\n"+c+probe, text=True, check=True)
    report = subprocess.check_output([exe], timeout=10, text=True)
    if "--measure" in sys.argv:
        print(report)
