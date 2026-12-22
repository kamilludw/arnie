"""Native mailbox round trips, guarded errors, ownership and bounded rejection."""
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
    STAY HERE Q = string . formatAddressList ( F )
    WHAT IF THIS IS A DREAM Q != NO CHANCE
        TAKE IT BACK Q
    TAKE IT BACK "bad"

IT'S SHOWTIME
    TALK TO THE HAND PACK([MARK("Jo"), MARK("j@x")])
    TALK TO THE HAND PACK(string . parseAddressList ( MARK("j@x") ))
"""
expected = ["Jo", "j@x", '"Jo" <j@x>', "j@x", "j@x"]

def literal(s):
    return json.dumps(s, ensure_ascii=False).replace("\\u0000", "\\0")

for i, (raw, fields, packed) in enumerate([
    (" A B <a.b+tag@Ex-2.org> , <a@b> ", "A B|a.b+tag@Ex-2.org||a@b",
     '"A B" <a.b+tag@Ex-2.org>, a@b'),
    ('"D, \\"Jo\\" \\\\" <j@x>', 'D, "Jo" \\|j@x', '"D, \\"Jo\\" \\\\" <j@x>'),
    ("x@a,x@a", "|x@a||x@a", "x@a, x@a"),
    ("a"*64+"@"+"d"*63, "|"+"a"*64+"@"+"d"*63, "a"*64+"@"+"d"*63),
]):
    source += f'''    STAY HERE F{i} = string.parseAddressList({literal(raw)})
    TALK TO THE HAND string.join(F{i}, "|")
    TALK TO THE HAND PACK(F{i})
    TALK TO THE HAND PACK(string.parseAddressList(PACK(F{i})))
'''
    expected.extend([fields, packed, packed])
for bad in ["", "a@b,", ",a@b", "a@b,,c@d", "a@b, Team:;", "Team: a@b;", "a@b (Name)",
            '"a"@x', "a@[127.0.0.1]", ".a@x", "a.@x", "a..b@x", "a@x..y", "a@x.",
            "a@.x", "a@-x", "a@x-", "a@x_y", "a@", "@x", "a@@x", "a@x, b@-y",
            "a@"+"x"*64, "a"*65+"@x", "a@"+"a."*126+"x", "a@x\r\nBcc: b@y", "a@x\0",
            '"a\nb" <a@x>', '"a\\q" <a@x>', '"a\\', '"a <a@x>', '"" <a@x>', "A <a@x",
            "=?ascii?Q?X?= <x@y>", "é <x@y>", "a@x\t", "A <a@b> junk"]:
    source += f'    TALK TO THE HAND list.length(string.parseAddressList({literal(bad)}))\n'
    expected.append("0")
for fields in [[], ["a"], ["A", "a@x", "B"], ["Jo\nBcc:", "a@x"], ["", "a@x\r"],
               ["", "a@x, b@y"], ["", "a@x", "", "b@-y"], ["é", "a@x"], ["\0", "a@x"],
               ["=?ascii?Q?X?=", "x@y"]]:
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
        ("string.parseAddressList(1)", "E010"),
        ("string.formatAddressList(1)", "E010"),
        ("string.parseAddressList()", "E021"),
        ('string.parseAddressList(string.formatAddressList(["?"]))', "E010"),
    ]:
        invoke(["check"], "IT'S SHOWTIME\n    STAY HERE _ = " + expr + "\n", error)
    example = Path("examples/network/mail.arn").read_text()
    assert invoke(["fmt", "--stdout"], example) == example
    assert invoke(["run"], example) == Path("tests/output/mail.txt").read_text()

    probe = """
#undef main
#include <assert.h>
#include <time.h>
int main(void) {
    char buf[16385];
    String s = {.bytes=buf};
    for (int count=64; count<=2048; count*=2) {
        for (int i=0; i<count; i++) memcpy(buf+5*i,"a@x, ",5);
        s.length = count*5-2;
        clock_t start = clock();
        for (int i=0; i<100; i++) {
            List fields = mail_parse(&s,1,1,0,0);
            assert(fields.length==count*2);
            OptString out = mail_format(fields,1,1,0,0);
            assert(out.present && out.value->length==s.length && !memcmp(out.value->bytes,buf,s.length));
            arc(out.value,0);
            arcList(fields,0);
        }
        printf("%d %.3f%c",count,1000.0*(clock()-start)/CLOCKS_PER_SEC,10);
    }
    memcpy(buf+s.length,", a@x",5);
    s.length += 5;
    assert(!mail_parse(&s,1,1,0,0).length);
    memset(buf,'A',sizeof buf);
    memcpy(buf+16384-6," <a@x>",6);
    s.length = 16384;
    assert(!mail_parse(&s,1,1,0,0).length); // quotes would overflow
    buf[0] = '"';
    buf[16384-7] = '"';
    List edge = mail_parse(&s,1,1,0,0);
    assert(edge.length==2);
    arcList(edge,0);
    buf[s.length++] = ' ';
    assert(!mail_parse(&s,1,1,0,0).length);
    assert(!arc_live);
}
"""
    subprocess.run(["cc", "-std=c17", "-O2", "-x", "c", "-", "-o", exe],
                   input="#define main program_main\n"+c+probe, text=True, check=True)
    report = subprocess.check_output([exe], timeout=10, text=True)
    if "--measure" in sys.argv:
        print(report)
