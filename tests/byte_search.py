"""Binary search and splitting, with a reference oracle and KMP cost checks."""
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
program = """LEARN IT WELL FIRST(B: bytes, Q: bytes) int?
    TAKE IT BACK bytes.search(B, Q)

DO IT LEARN IT WELL TRACE(N: int) bytes
    TALK TO THE HAND N
    TAKE IT BACK bytes.fromInt(N)

IT'S SHOWTIME
    TALK TO THE HAND FIRST(TRACE(255), TRACE(0)) == NO CHANCE
    TALK TO THE HAND bytes.searchLast(TRACE(254), TRACE(1)) == NO CHANCE
    TALK TO THE HAND list.length(bytes.split(TRACE(253), TRACE(2)))
"""
expected = "255\n0\nAFFIRMATIVE\n254\n1\nAFFIRMATIVE\n253\n2\n1\n"


def literal(data):
    if not data:
        return 'bytes.encode("")'
    value = f"bytes.fromInt({data[0]})"
    for byte in data[1:]:
        value = f"bytes.concat({value}, bytes.fromInt({byte}))"
    return value


for i, (source, sep) in enumerate([
    (b"\xff\0\xff\0\xff", b"\xff\0\xff"), (b"aaa", b"aa"), (b"", b""),
    (b"", b"x"), (b"x", b"xx"), (b"a\0\0b\0", b"\0"), (b"abc", b"."),
    (b"\xc3\xa9\xff", b""), (b"\xc3\xa9", b"\xa9"), (b"ababc", b"abc"),
    (b"abab", b"ab"), ("猫x猫x".encode(), b"x"),
]):
    program += f"    STAY HERE B{i} = {literal(source)}\n    STAY HERE Q{i} = {literal(sep)}\n"
    for name, index in [("search", source.find(sep)), ("searchLast", source.rfind(sep))]:
        result = f"P{i}{name.upper()}"
        program += f"    STAY HERE {result} = bytes.{name}(B{i}, Q{i})\n"
        program += f"    WHAT IF THIS IS A DREAM {result} != NO CHANCE\n        TALK TO THE HAND {result}\n"
        if index >= 0:
            expected += f"{index}\n"
    parts = source.split(sep) if sep else [bytes([x]) for x in source]
    program += f"    STAY HERE L{i} = bytes.split(B{i}, Q{i})\n    TALK TO THE HAND list.length(L{i})\n"
    expected += f"{len(parts)}\n"
    for j, part in enumerate(parts):
        program += f"    TALK TO THE HAND L{i}[{j}] == {literal(part)}\n"
        expected += "AFFIRMATIVE\n"

probe = r"""
#undef main
#include <assert.h>
int main(void) {
    for (size_t n=65536; n<=262144; n*=2) {
        size_t m = n/64;
        char *buf = malloc(n), *pat = malloc(m);
        memset(buf,'a',n);
        memset(pat,'a',m);
        pat[m-1] = 'b';
        String s = {.bytes=buf,.length=n}, q = {.bytes=pat,.length=m};
        for (int op=0; op<3; ++op) {
            match_steps = match_bytes = 0;
            if (op == 0) assert(!byte_search(&s,&q).present);
            if (op == 1) assert(!byte_search_last(&s,&q).present);
            if (op == 2) {
                List a = byte_split(&s,&q,1,1,0,0);
                assert(a.length == 1 && (*(String **)a.store->items)->length == n);
                arcList(a,0);
            }
            assert(match_steps >= n && match_steps <= 2*(n+m));
            assert(match_bytes == m*sizeof(size_t));
            assert(!arc_live && !arc_bytes);
            printf("%zu %d %zu %zu\n",n,op,match_steps,match_bytes);
        }
        buf[n-1] = 'b';
        OptInt pos = byte_search_last(&s,&q);
        assert(pos.present && pos.value == (int64_t)(n-m));
        free(buf);
        free(pat);
    }
}
"""

with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "search.arn"
    for name in ["search", "searchLast", "split"]:
        call = f'bytes . {name} ( bytes.fromInt(1), bytes.fromInt(2) )'
        expr = f"list.length({call})" if name == "split" else f"{call} == NO CHANCE"
        path.write_text(f"IT'S SHOWTIME\n    TALK TO THE HAND {expr}\n")
        assert subprocess.check_output([compiler, "run", path]) == (b"1\n" if name == "split" else b"AFFIRMATIVE\n")
        for args, diagnostic in [
            ('"a", bytes.fromInt(1)', "E010: expected bytes"),
            ('bytes.fromInt(0), 1', "E010: expected bytes"),
            ('bytes.fromInt(0), bytes.parseIP("")', "E010: check against NO CHANCE"),
            ('bytes.fromInt(0),', "E021: missing built-in argument"),
            ('bytes.fromInt(0), bytes.fromInt(1), 2', "E021: expected ')' after built-in arguments"),
        ]:
            path.write_text(f"IT'S SHOWTIME\n    STAY HERE _ = bytes.{name}({args})\n")
            bad = subprocess.run([compiler, "check", path], capture_output=True, text=True)
            assert bad.returncode == 1 and diagnostic in bad.stderr, bad

    path.write_text(program)
    path.write_bytes(subprocess.check_output([compiler, "fmt", path, "--stdout"]))
    subprocess.run([compiler, "fmt", path, "--check"], check=True)
    c = subprocess.check_output([compiler, "emit-c", path], text=True)
    exe = path.with_suffix("")
    cc = ["cc", "-std=c17", "-x", "c", "-", "-o", exe, "-O1",
          "-fsanitize=address,undefined", "-fno-sanitize-recover=all"]
    subprocess.run(cc, input=c, text=True, check=True)
    result = subprocess.run([exe], cwd=d, capture_output=True, check=True)
    assert result.stdout == expected.encode() and not result.stderr, result
    subprocess.run([*cc, "-Dmain=app", "-DARNIE_MATCH_STATS", "-DARNIE_ARC_STATS"],
                   input=c + probe, text=True, check=True)
    costs = subprocess.check_output([exe], text=True, timeout=15)
    if "--measure" in sys.argv:
        print(costs, end="")
