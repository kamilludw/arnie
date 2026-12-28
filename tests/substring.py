"""Compare native offsets with Python and bound work on repeated prefixes."""
from pathlib import Path
import subprocess
import sys
import tempfile

program = r'''LEARN IT WELL FIRST(S: string, Q: string) int?
    TAKE IT BACK string.search(S, Q)

DO IT LEARN IT WELL MARK(S: string) string
    TALK TO THE HAND S
    TAKE IT BACK string.concat(S, "")

IT'S SHOWTIME
    TALK TO THE HAND FIRST(MARK("abc"), MARK("d")) == NO CHANCE
'''
expected = ["abc", "d", "AFFIRMATIVE"]


def literal(s):
    return '"' + s.replace("\0", r"\0") + '"'


cases = [("", ""), ("", "a"), ("a", ""), ("a", "aa"), ("aba", "aba"),
         ("aaaaa", "aa"), ("é🦋é\0猫猫", "猫"), ("éé", "é"),
         ("🦋\0é\0", "\0"), ("ababcabc", "abc"), ("abaca", "ba")]
for width in [2, 3, 15, 16, 17, 32, 257]:
    pat = "a" * (width - 1) + "b"
    cases.extend([("a" * (2 * width), pat), ("猫" + "a" * width + pat * 2, pat),
                  ("x" + "a" * width + "x", "x" + "a" * (width - 2) + "x")])

for i, (s, q) in enumerate(cases):
    program += f"    STAY HERE S{i} = {literal(s)}\n    STAY HERE Q{i} = {literal(q)}\n"
    for name, call, offset in [
        ("T", f"FIRST(S{i}, Q{i})", s.find(q)),
        ("B", f"bytes.search(bytes.encode(S{i}), bytes.encode(Q{i}))", s.encode().find(q.encode())),
    ]:
        program += f"""    STAY HERE {name}{i} = {call}
    WHAT IF THIS IS A DREAM {name}{i} != NO CHANCE
        TALK TO THE HAND {name}{i}
    I GUESS NOT
        TALK TO THE HAND -1
"""
        expected.append(str(offset))
    program += f'''    TALK TO THE HAND string.replace(S{i}, Q{i}, "X")
    TALK TO THE HAND string.join(string.split(S{i}, Q{i}), "|")
'''
    expected.extend([s.replace(q, "X"), "|".join(s.split(q) if q else s)])

# Count KMP transitions and cumulative table bytes, including repeat scans.
instrument = r'''
#define _POSIX_C_SOURCE 200809L
#include <string.h>
static size_t skips;
#undef memchr
#define memchr(...) (++skips, memchr(__VA_ARGS__))
'''
probe = r'''
#undef main
#include <assert.h>
int main(void) {
    char dense[65536];
    memset(dense,'a',sizeof dense);
    String run = {.bytes=dense,.length=sizeof dense}, middle = {.bytes="abaa",.length=4};
    assert(!byte_search(&run,&middle).present);
    assert(!text_search(&run,&middle).present);
    assert(skips <= 8);
    char raw[] = {0, -1, 0, -1, 0};
    String b = {.bytes=raw,.length=5}, key = {.bytes=raw+1,.length=3};
    OptInt first = byte_search(&b,&key);
    assert(first.present && first.value == 1);
    String short_text = {.bytes="0123456789abcdefg",.length=17};
    for (size_t width=1; width<=16; ++width) {
        String part = {.bytes=short_text.bytes+17-width,.length=width};
        OptInt pos = byte_search(&short_text,&part);
        assert(pos.present && pos.value == (int64_t)(17-width));
    }
    assert(match_bytes == 0);
    for (size_t n=65536; n<=262144; n*=2) {
        size_t m = n/64;
        char *buf = malloc(n), *pat = malloc(m);
        memset(buf,'a',n);
        memset(pat,'a',m);
        pat[m-1] = 'b';
        String s = {.bytes=buf,.length=n}, q = {.bytes=pat,.length=m};
        for (int hit=0; hit<=1; ++hit) {
            if (hit) buf[n-1] = 'b';
            for (int op=0; op<5; ++op) {
                match_steps = match_bytes = 0;
                if (op < 2) {
                    OptInt pos = op ? byte_search(&s,&q) : text_search(&s,&q);
                    assert(pos.present == hit && (!hit || pos.value == (int64_t)(n-m)));
                } else if (op < 4) {
                    List a = op == 2 ? text_split(&s,&q,1,1,0,0) : byte_split(&s,&q,1,1,0,0);
                    assert(a.length == 1+hit);
                    assert((*(String **)a.store->items)->length == (hit ? n-m : n));
                    arcList(a,0);
                } else {
                    String *out = text_replace(&s,&q,&empty_string,1,1,0,0);
                    assert(out->length == (hit ? n-m : n));
                    arc(out,0);
                }
                assert(match_bytes == m*sizeof(size_t));
                size_t scans = op == 4 && hit ? 2 : 1;
                assert(match_steps >= n && match_steps <= 2*(scans*n+m));
                assert(!arc_live && !arc_bytes);
            }
        }
        free(buf);
        free(pat);
    }
}
'''

with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "main.arn"
    for expr, error in [('string.search("x", 1)', "E010"), ('bytes.search("x", 0)', "E010"),
                        ('string.search("x", )', "E021")]:
        path.write_text(f"IT'S SHOWTIME\n    STAY HERE _ = {expr}\n")
        p = subprocess.run([sys.argv[1], "check", path], capture_output=True)
        assert p.returncode == 1 and error.encode() in p.stderr and not p.stdout, p
    path.write_text(program)
    fmt = [sys.argv[1], "fmt", path, "--stdout"]
    path.write_bytes(subprocess.check_output(fmt))
    subprocess.run([sys.argv[1], "fmt", path, "--check"], check=True)
    assert path.read_bytes() == subprocess.check_output(fmt)
    code = subprocess.check_output([sys.argv[1], "emit-c", path])
    exe = path.with_suffix("")
    cc = ["cc", "-std=c17", "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
          "-DARNIE_ARC_STATS", "-x", "c", "-", "-o", exe]
    subprocess.run(cc, input=code, check=True)
    p = subprocess.run([exe], capture_output=True, check=True)
    assert p.stdout == ("\n".join(expected) + "\n").encode(), p
    assert b" live=0 live_bytes=0 " in p.stderr, p
    subprocess.run([*cc, "-Dmain=app", "-DARNIE_MATCH_STATS"], input=instrument.encode() + code + probe.encode(), check=True)
    subprocess.run([exe], check=True, timeout=15)
