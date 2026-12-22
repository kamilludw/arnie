"""Exercise both cookie grammars and ownership in generated C."""
import json
from pathlib import Path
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

LEARN IT WELL READ(S: string) [string]
    TAKE IT BACK string . parseCookie ( S )

IT'S SHOWTIME
    TALK TO THE HAND string.concat(string.join(READ(MARK("x=1")), "|"), string.join(string . parseSetCookie ( MARK("x=2") ), "|"))
"""
expected = ["x=1", "x=2", "x|1x|2"]
for call, raw, result in [
    ("parseCookie", ' A="1=="; A=;a=3 ', "A|1==|A||a|3"),
    ("parseCookie", 'Secure=ok; SameSite=X', "Secure|ok|SameSite|X"),
    ("parseSetCookie", 'x=""; secure; HTTPONLY; sameSITE=nOne; Partitioned',
     "x||secure||HTTPONLY||sameSITE|nOne|Partitioned|"),
    ("parseSetCookie", "x=a; Path=/a b; Domain=.example.org; Max-Age=-1; Path=/; SameSite=Strict",
     "x|a|Path|/a b|Domain|.example.org|Max-Age|-1|Path|/|SameSite|Strict"),
    ("parseSetCookie", "x=a; Expires=Thu, 29 Feb 2024 23:59:59 GMT; Max-Age=0",
     "x|a|Expires|Thu, 29 Feb 2024 23:59:59 GMT|Max-Age|0"),
]:
    source += f'    TALK TO THE HAND string.join(string.{call}({json.dumps(raw)}), "|")\n'
    expected.append(result)

for call in ["parseCookie", "parseSetCookie"]:
    bad = ["", " ", "=x", "x", "a b=x", "x=y;", "x=y;;z=z", "x=y, z=z", 'x="a',
           'x="a b"', "x=a b", "x=a\\b", "x=é", "x=a\0", "x=a\r\n", "x=a\t"]
    if call == "parseCookie":
        bad += ["x=a; Secure", "x=a; =a", "x=a; b"]
    else:
        bad += ["x=a; "+attr for attr in [
            "Secure=0", "HttpOnly=", "Partitioned=no", "SameSite", "SameSite=", "SameSite=bad",
            "Path", "Path=", "Path=/, b=y", "Path=/a\0", "Path=/\n", "Bad Name=x", "Unknown",
            "Domain=..example.org", "Domain=-x", "Domain=x.", "Domain="+"a"*64,
            "Max-Age=", "Max-Age=-", "Max-Age=1s", "Max-Age=+5", "Expires=bad",
            "Expires=Wed, 29 Feb 2023 10:00:00 GMT", "Expires=Wed, 09 Jun 2021 24:00:00 GMT",
            "Expires=Wed, 09 Jun 2021 10:00:00 GMT, b=y"]]
    for raw in bad:
        literal = json.dumps(raw, ensure_ascii=False).replace("\\u0000", "\\0")
        source += f'    TALK TO THE HAND list.length(string.{call}({literal}))\n'
        expected.append("0")

probe = """
#undef main
#include <assert.h>
#include <time.h>
int main(void) {
    char buf[16385];
    memset(buf,'a',sizeof buf);
    buf[1] = '=';
    String s = {.bytes=buf,.length=16384};
    List edge = cookie_request(&s,1,1,0,0);
    assert(edge.length==2);
    arcList(edge,0);
    s.length++;
    assert(!cookie_response(&s,1,1,0,0).length);
    for (int i=0; i<2049; ++i) memcpy(buf+i*3,"a=;",3);
    s.length = 2048*3-1;
    edge = cookie_request(&s,1,1,0,0);
    assert(edge.length==4096);
    arcList(edge,0);
    s.length += 3;
    assert(!cookie_request(&s,1,1,0,0).length);
    for (int n=1000; n<=100000; n*=10) {
        clock_t start = clock();
        for (int i=0; i<n; ++i) {
            char *raw = i%2 ? "x=1; Secure" : "x=2; x=3";
            s = (String){.bytes=raw,.length=strlen(raw)};
            List f = i%2 ? cookie_response(&s,1,1,0,0) : cookie_request(&s,1,1,0,0);
            assert(f.length==4);
            String **items = (String **)f.store->items;
            assert(items[1]->length==1 && items[1]->bytes[0]==raw[2]);
            assert(items[3]->length==(size_t)(1-i%2));
            arcList(f,0);
            assert(!arc_live);
        }
        printf("%d %.3f%c",n,1000.0*(clock()-start)/CLOCKS_PER_SEC,10);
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
    assert p.returncode == 0 and p.stdout.splitlines() == expected, p
    assert "live=0 live_bytes=0 " in p.stderr, p
    for call in ["parseCookie", "parseSetCookie"]:
        for args, error in [("1", "E010"), ("", "E021")]:
            invoke(["check"], f"IT'S SHOWTIME\n    STAY HERE _ = string.{call}({args})\n", error)
    subprocess.run(["cc", "-std=c17", "-O2", "-x", "c", "-", "-o", exe],
                   input="#define main program_main\n"+c+probe, text=True, check=True)
    report = subprocess.check_output([exe], timeout=10, text=True)
    if "--measure" in sys.argv:
        print(report)
    example = Path("examples/network/cookies.arn").read_text()
    assert invoke(["fmt", "--stdout"], example) == example
    assert invoke(["run"], example) == Path("tests/output/cookies.txt").read_text()
