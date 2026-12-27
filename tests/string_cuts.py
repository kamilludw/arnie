"""Exact first and last cuts, including ownership and repeated near matches."""
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
program = r"""LEARN IT WELL FIRST(S: string, Q: string) [string]
    TAKE IT BACK string.cut(S, Q)

DO IT LEARN IT WELL TRACE(S: string) string
    TALK TO THE HAND S
    TAKE IT BACK string.concat(S, "")

IT'S SHOWTIME
    TALK TO THE HAND string.join(FIRST(TRACE("a=b=c"), TRACE("=")), "|")
    TALK TO THE HAND string.join(string.cutLast(TRACE("x:y:z"), TRACE(":")), "|")
    STAY HERE DATA, ERR = ioRead("data")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        STAY HERE S = string.decode(DATA)
        WHAT IF THIS IS A DREAM S != NO CHANCE
            STAY HERE Q = string.decode(bytes.fromInt(0))
            WHAT IF THIS IS A DREAM Q != NO CHANCE
                TALK TO THE HAND string.join(string.cut(S, Q), "|")
                TALK TO THE HAND string.join(string.cutLast(S, Q), "|")
"""
expected = b"a=b=c\n=\na|b=c\nx:y:z\n:\nx:y|z\na|b\0c\na\0b|c\n"
for source, sep in [
    ("ababa", "aba"), ("aaa", "aa"), ("a猫b猫c", "猫"), ("x", ""),
    ("", ""), ("", "x"), ("a", "ab"), ("abc", "."), ("::", "::"),
    ("aaaaabaaaaab", "aaab"), ("a.b.c", "."), ("ababababca", "ababca"), ("é", "é"),
]:
    for name, index in [("cut", source.find(sep)), ("cutLast", source.rfind(sep))]:
        call = f'string.{name}("{source}", "{sep}")'
        program += f'    TALK TO THE HAND list.length({call})\n'
        program += f'    TALK TO THE HAND string.join({call}, "|")\n'
        expected += (b"0\n\n" if index < 0 else
                     f"2\n{source[:index]}|{source[index+len(sep):]}\n".encode())

probe = r"""
#undef main
#include <assert.h>
int main(void) {
    size_t n = 262144, m = 4096;
    char *buf = malloc(n), *pat = malloc(m);
    memset(buf,'a',n);
    memset(pat,'a',m);
    pat[m-1] = 'b';
    String s = {.bytes=buf,.length=n}, q = {.bytes=pat,.length=m};
    assert(!text_cut(&s,&q,1,1,0,0).length);
    assert(!text_cut_last(&s,&q,1,1,0,0).length);
    buf[n-1] = 'b';
    List match = text_cut_last(&s,&q,1,1,0,0);
    assert(match.length == 2 && ((String **)match.store->items)[0]->length == n-m);
    arcList(match,0);
    for (size_t i=0; i<n; i+=2) memcpy(buf+i,"a,",2);
    q = (String){.bytes=",",.length=1};
    for (int i=0; i<3; ++i) {
        arc_allocations = 0;
        List a = i == 0 ? text_cut(&s,&q,1,1,0,0) :
                 i == 1 ? text_cut_last(&s,&q,1,1,0,0) : text_split(&s,&q,1,1,0,0);
        assert(a.length == (int64_t)(i == 2 ? n/2+1 : 2));
        assert(arc_allocations == (i == 2 ? n/2 : i == 0 ? 2 : 1));
        size_t slots = list_slots(a.store->capacity,a.store->width);
        size_t bytes = arc_bytes + sizeof(Storage) + slots*a.store->width;
        printf("%d %zu %zu\n",i,arc_allocations,bytes);
        arcList(a,0);
        assert(!arc_live && !arc_bytes);
    }
    free(buf);
    free(pat);
}
"""

with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "cuts.arn"
    for name in ["cut", "cutLast"]:
        path.write_text(f"""IT'S SHOWTIME
    TALK TO THE HAND list.length(string . {name} ( "a", "x" ))
""")
        assert subprocess.check_output([compiler, "run", path]) == b"0\n"
        for args, diagnostic in [
            ('"a", 1', "E010: expected string"),
            ('1, "a"', "E010: expected string"),
            ('"a", string.decode(bytes.fromInt(255))', "E010: check against NO CHANCE"),
            ('"a",', "E021: missing built-in argument"),
            ('"a", "b", "c"', "E021: expected ')' after built-in arguments"),
        ]:
            path.write_text(f"IT'S SHOWTIME\n    STAY HERE _ = string.{name}({args})\n")
            bad = subprocess.run([compiler, "check", path], capture_output=True, text=True)
            assert bad.returncode == 1 and diagnostic in bad.stderr, bad

    path.write_text(program)
    path.with_name("data").write_bytes(b"a\0b\0c")
    path.write_bytes(subprocess.check_output([compiler, "fmt", path, "--stdout"]))
    subprocess.run([compiler, "fmt", path, "--check"], check=True)
    c = subprocess.check_output([compiler, "emit-c", path], text=True)
    exe = path.with_suffix("")
    cc = ["cc", "-std=c17", "-x", "c", "-", "-o", exe, "-O1",
          "-fsanitize=address,undefined", "-fno-sanitize-recover=all"]
    subprocess.run(cc, input=c, text=True, check=True)
    result = subprocess.run([exe], cwd=d, capture_output=True, check=True)
    assert result.stdout == expected and not result.stderr, result
    subprocess.run([*cc, "-Dmain=app", "-DARNIE_ARC_STATS"],
                   input=c + probe, text=True, check=True)
    costs = subprocess.check_output([exe], text=True, timeout=15)
    if "--measure" in sys.argv:
        print(costs, end="")
