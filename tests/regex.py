"""Capture, syntax, resource limits and bounded nonmatch cases."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def invoke(args, source, error=None):
    path.write_text(source)
    p = subprocess.run([sys.argv[1], *args, path], capture_output=True, text=True)
    if error:
        assert p.returncode == 1 and error in p.stderr, p
    else:
        assert p.returncode == 0 and not p.stderr, p
    return p.stdout


with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "main.arn"
    source = """DO IT LEARN IT WELL MARK(S: string) string
    TALK TO THE HAND S
    TAKE IT BACK string.concat(S, "")

LEARN IT WELL FIND(S: string, P: string) [int]
    TAKE IT BACK string . regex ( S, P )

IT'S SHOWTIME
    STAY HERE A = FIND(MARK("aaab"), MARK("^(a*)(a?)b$"))
    REPEAT I in A
        TALK TO THE HAND I
    STAY HERE DATA, ERR = ioRead("input")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        STAY HERE S = string.decode(DATA)
        WHAT IF THIS IS A DREAM S != NO CHANCE
            TALK TO THE HAND list.length(FIND(S, "a*a*a*a*a*a*a*a*b"))
            TALK TO THE HAND list.length(FIND(S, "^.$"))
"""
    expected = ["aaab", "^(a*)(a?)b$", "0", "4", "0", "3", "3", "3", "0", "0"]
    cases = [
        ("", "", [0, 0]), ("", "^()$", [0]*4), ("a", "$", [1, 1]),
        ("ba", "^a", []), ("ba", "a$", [1, 2]), ("a", "a+a", []),
        ("aaa", "(a+)(a+)", [0, 3, 0, 2, 2, 3]),
        ("é🦋", ".(.)", [0, 2, 1, 2]), ("a\nb", "a.b", [0, 3]),
        ("a.", r"\.", [1, 2]), ("aab", "a?ab", [0, 3]),
        ("é"*128, "é"*128, [0, 128]), ("", "a"*129, [-2]),
        ("", "()"*8, [0]*18), ("", "()"*9, [-3]),
    ]
    cases += [("a", p, [-1]) for p in [
        "(", ")", "(a)+", "a|b", "[a]", "a{2}", "a**", "*", "a+?",
        "(?=a)", r"(a)\1", r"\d", "\\", "^*", "$?", "a^", "$a",
    ]]
    for i, (s, p, offsets) in enumerate(cases):
        a, b = (json.dumps(x, ensure_ascii=False) for x in (s, p))
        b = b.replace("{", r"\{").replace("}", r"\}")
        source += f"""    STAY HERE M{i} = FIND({a}, {b})
    TALK TO THE HAND list.length(M{i})
    REPEAT X in M{i}
        TALK TO THE HAND X
"""
        expected.extend(map(str, [len(offsets), *offsets]))
    source = source.replace("IT'S SHOWTIME", """DO IT LEARN IT WELL LIMIT() int
    TALK TO THE HAND "limit"
    TAKE IT BACK 2

LEARN IT WELL ALL(S: string, P: string, N: int) [int]
    TAKE IT BACK string . regexAll ( S, P, N )

IT'S SHOWTIME""")
    source += """    TALK TO THE HAND list.length(ALL(MARK("banana"), MARK("a"), LIMIT()))
"""
    expected += ["banana", "a", "limit", "4"]
    scans = [
        ("🦋猫", "", 9223372036854775807, [0, 0, 1, 1, 2, 2]),
        ("", "()", 1, [0]*4),
        ("aa🦋b", "(a*)", 5, [0, 2, 0, 2, 3, 3, 3, 3, 4, 4, 4, 4]),
        ("babb", "(a?)b", 3, [0, 1, 0, 0, 1, 3, 1, 2, 3, 4, 3, 3]),
        ("猫x猫x猫", "(猫)", 2, [0, 1, 0, 1, 2, 3, 2, 3]),
        ("aaaaa", "aa", 8, [0, 2, 2, 4]),
        ("aaa", "^a", 8, [0, 1]), ("aaa", "$", 8, [3, 3]),
        ("abc", "z", 8, []), ("abc", ".", 0, []),
        ("abc", ".", -1, [-4]), ("abc", "(", 0, [-1]),
        ("aa", "(a)?", 1, [-1]), ("", "a"*129, 1, [-2]),
        ("", "()"*9, 1, [-3]),
        ("aaabaa", "(a+)(a*)", 3, [0, 3, 0, 3, 3, 3, 4, 6, 4, 6, 6, 6]),
    ]
    for i, (s, pattern, limit, offsets) in enumerate(scans):
        source += f"""    STAY HERE R{i} = ALL("{s}", "{pattern}", {limit})
    TALK TO THE HAND list.length(R{i})
    REPEAT X in R{i}
        TALK TO THE HAND X
"""
        expected.extend(map(str, [len(offsets), *offsets]))
    for args, code in [('1, "", 1', "E010"), ('"", 1, 1', "E010"),
                       ('"", "", ""', "E010"), ('"", ""', "E021"),
                       ('"", "", 1, 2', "E021")]:
        invoke(["check"], f"""IT'S SHOWTIME
    TALK TO THE HAND list.length(string.regexAll({args}))
""", code)
    canonical = invoke(["fmt", "--stdout"], source)
    assert invoke(["fmt", "--stdout"], canonical) == canonical
    c = invoke(["emit-c"], canonical)
    exe = path.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-O2", "-DARNIE_ARC_STATS",
                    "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "-x", "c", "-", "-o", exe], input=c, text=True, check=True)
    for data in [b"a"*100000, b"\0"]:
        (path.parent / "input").write_bytes(data)
        expected[9] = str(2 if len(data) == 1 else 0)
        p = subprocess.run([exe], cwd=d, capture_output=True, text=True, timeout=10)
        assert p.returncode == 0 and p.stdout.splitlines() == expected, p
        assert "live=0 live_bytes=0 " in p.stderr, p
    for args, code in [('1, ""', "E010"), ('"", 1', "E010"), ('""', "E021"),
                       ('"", "", ""', "E021")]:
        invoke(["check"], f"""IT'S SHOWTIME
    TALK TO THE HAND list.length(string.regex({args}))
""", code)

    if "--measure" in sys.argv:
        import statistics
        probe = r"""
#undef main
#include <time.h>
#include <assert.h>
int main(void) {
    const char *patterns[] = {"(a*)(a?)","(a+)(.+)","(.*)(a*)b","(a?)(.*)a",
        "^(.+)b$","a*b?a+","a+aa","a.*ab",".*a+b*","a*b","a?()b","a*$"};
    for (size_t i=0; i<sizeof patterns/sizeof *patterns; ++i) {
        String pattern = {0,patterns[i],strlen(patterns[i])};
        for (unsigned bits=1; bits<256; ++bits) {
            char text[8];
            String input = {0,text,0};
            for (unsigned n=bits; n>1; n>>=1) text[input.length++] = (n&1) ? 'a' : 'b';
            List a = text_regex(&input,&pattern), b = text_regex_all(&input,&pattern,1);
            assert(a.length==b.length);
            if (a.length) assert(!memcmp(a.store->items,b.store->items,a.length*sizeof(int64_t)));
            arcList(a,0);
            arcList(b,0);
        }
    }
    char data[1024];
    memset(data,'a',sizeof data);
    String pattern = {0,"(a)",3};
    for (int round=0; round<10; ++round) {
        for (int k=0; k<2; ++k) {
            int single = k ^ (round%2);
            String input = {0,data,sizeof data};
            size_t capacity = 0;
            clock_t start = clock();
            int n = 0;
            while (input.length) {
                List m = single ? text_regex_all(&input,&pattern,1024) : text_regex(&input,&pattern);
                assert(m.length == (single ? 4096 : 4));
                int64_t *v = (int64_t *)m.store->items;
                for (int i=0; i<m.length; i+=4) {
                    assert(v[i]==i/4 && v[i+1]==i/4+1 && v[i+2]==v[i] && v[i+3]==v[i+1]);
                    ++n;
                }
                capacity = m.store->capacity*m.store->width;
                input.bytes += m.length/4;
                input.length -= m.length/4;
                arcList(m,0);
            }
            assert(n==1024);
            printf("%d %zu %.6f\n",single,capacity,1000.0*(clock()-start)/CLOCKS_PER_SEC);
        }
    }
}
"""
        subprocess.run(["cc", "-std=c17", "-O2", "-Dmain=arnie_main", "-x", "c",
                        "-", "-o", exe], input=c+probe, text=True, check=True)
        rows = [r.split() for r in subprocess.check_output([exe], text=True).splitlines()]
        for mode, label in enumerate(["repeated", "single"]):
            samples = [(int(b), float(t)) for m, b, t in rows[2:] if int(m) == mode]
            assert len(samples) == 9
            print(label, "capacity bytes", max(b for b, _ in samples),
                  "median CPU ms", statistics.median(t for _, t in samples))
