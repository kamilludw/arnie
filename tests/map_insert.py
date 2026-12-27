"""Check table work in generated C, including a pointer into moving storage."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile

source = """IT'S SHOWTIME
    LIQUID METAL M = {"a": "one", "i": "two", "q": "three", "y": "four"}
    STAY HERE FIRST = M["a"]
    WHAT IF THIS IS A DREAM FIRST != NO CHANCE
        M = map.put(M, "A", FIRST)
    STAY HERE _ = map.put(M, "B", "hidden")
    TALK TO THE HAND M["B"] == NO CHANCE
    M = map.put(M, "B", "visible")
    REPEAT K, V in M
        TALK TO THE HAND "{K} {V}"
"""
sets = """    LIQUID METAL S = {"a", "i", "q", "y"}
    STAY HERE OLD = S
    S = set.add(S, "A")
    S = set.add(S, "i")
    TALK TO THE HAND set.length(OLD)
    REPEAT K in S
        TALK TO THE HAND K
"""
expected = "AFFIRMATIVE\na one\ni two\nq three\ny four\nA one\nB visible\n"
probe = r"""
#undef main
#include <assert.h>
static void check(int set) {
    Map m = {0};
    visits = copied = requests = allocated = 0;
    for (size_t i=0; i<17; ++i) {
        char c = 'a'+i;
        String *key = build_string((&(Part){&c,1}),1,1,1,0,1);
        // At every growth pass the address of the second managed slot itself.
        void *item = &key;
        if (!set && (i==4 || i==8 || i==16)) item = m.store->items+sizeof key;
        Map next = set ? set_add(m,key,item,sizeof key,STRING_TAG)
                       : map_put(m,key,item,sizeof key,STRING_TAG);
        arc(key,0);
        arcMap(m,0);
        m = next;
        assert(m.length == (int64_t)i+1);
        assert(m.store->capacity == (i<4 ? 4 : i<8 ? 8 : i<16 ? 16 : 32));
        for (size_t j=0; j<=i; ++j) {
            assert(m.store->keys[j].text->bytes[0] == 'a'+j);
            String *value = ((String **)m.store->items)[j];
            assert(value->bytes[0] == (!set && (j==4 || j==8 || j==16) ? 'b' : 'a'+j));
        }
    }
    printf("%s %zu %zu %zu %zu\n",set ? "set" : "map",visits,copied,requests,allocated);
    String *key = m.store->keys[3].text;
    arcMap(m,1);
    visits = copied = 0;
    Map changed = set ? set_add(m,key,&key,sizeof key,STRING_TAG)
                      : map_put(m,key,&key,sizeof key,STRING_TAG);
    printf("shared %zu %zu\n",visits,copied);
    arcMap(changed,0);
    visits = copied = 0;
    Map removed = map_delete(m,(MapKey){.text=key});
    assert(removed.length == 16 && removed.store->keys[3].text->bytes[0] == 'e');
    assert(m.length == 17 && m.store->keys[3].text == key);
    printf("delete %zu %zu\n",visits,copied);
    if (set) {
        visits = 0;
        Map common = set_filter(m,removed,1);
        assert(common.length == 16);
        printf("intersection %zu\n",visits);
        visits = 0;
        Map only = set_filter(m,removed,0);
        assert(only.length == 1 && only.store->keys[0].text == key);
        printf("difference %zu\n",visits);
        visits = 0;
        Map joined = set_union((Map){0},m);
        assert(joined.length == 17);
        printf("union %zu\n",visits);
        for (int i=0; i<17; ++i) {
            assert(joined.store->keys[i].text == m.store->keys[i].text);
            if (i<16) assert(common.store->keys[i].text == removed.store->keys[i].text);
        }
        arcMap(joined,0);
        arcMap(only,0);
        arcMap(common,0);
    }
    arcMap(removed,0);
    arcMap(m,0);
    arcMap(m,0);
}
int main(void) {
    if (program()) return 2;
    check(0);
    assert(!arc_live && !arc_bytes);
    check(1);
    assert(!arc_live && !arc_bytes);
}
"""


def compile_and_run(code, extra=""):
    subprocess.run(["cc", "-std=c17", "-DARNIE_ARC_STATS", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", "-x", "c", "-", "-o", exe],
                   input=code+extra, text=True, check=True)
    p = subprocess.run([exe], capture_output=True, text=True, check=True, timeout=15)
    assert " live=0 live_bytes=0 " in p.stderr, p
    return p.stdout


compiler = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "work.arn"
    exe = path.with_suffix("")
    if sys.argv[2:] == ["--ir"]:
        path.write_text(source)
        ir = subprocess.check_output([compiler, "emit-ir", path], text=True)
        assert compile_and_run(ir) == expected
    path.write_text(source+sets)
    path.write_bytes(subprocess.check_output([compiler, "fmt", path, "--stdout"]))
    subprocess.run([compiler, "fmt", path, "--check"], check=True)
    code = subprocess.check_output([compiler, "emit-c", path], text=True)
    tag = re.search(r" = map_update\(.*sizeof v\d+,(\d+),0,0\);", code)[1]
    start = code.index("static Map map_copy(")
    end = code.index("static Map map_put(")
    # Count only table allocation requests, excluding the strings themselves.
    code = code[:start] + """
static size_t record(size_t n) { ++requests; allocated += n; return n; }
#define malloc(n) malloc(record(n))
#define calloc(n,s) calloc(record((n)*(s)),1)
#define realloc(p,n) realloc(p,record(n))
""" + code[start:end] + """
#undef malloc
#undef calloc
#undef realloc
""" + code[end:]
    code = code.replace("hash = hash*33", "++visits, hash = hash*33")
    code = code.replace("size_t prefix = skip", "copied += count*width; size_t prefix = skip")
    out = compile_and_run("""#include <stddef.h>
static size_t visits, copied, requests, allocated;
#define main program
""" + code, probe.replace("STRING_TAG", tag))
    prefix = expected+"4\na\ni\nq\ny\nA\n"
    assert out.startswith(prefix), out
    rows = out[len(prefix):].splitlines()
    print(*rows, sep="\n")
    assert rows[6:] == ["intersection 4", "difference 0", "union 4"]
    for i, kind in enumerate(("map", "set")):
        name, visits, copied, requests, allocated = rows[3*i].split()
        assert name == kind and (int(visits), int(copied)) == (21, 0)
        # One header and three arrays at each of four capacities. The cache
        # uses at most one extra word per dense slot after capacity four.
        assert int(requests) == 13 and int(allocated) == 64+32*60+8*56
        assert rows[3*i+1] == ("shared 1 136" if not i else "shared 1 0")
        assert rows[3*i+2] == "delete 1 128"
    path.write_text(source.replace('M["a"]', 'M[0]'))
    bad = subprocess.run([compiler, "check", path], capture_output=True)
    assert bad.returncode == 1 and not bad.stdout and b"E010" in bad.stderr, bad
