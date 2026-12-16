"""Compare two compilers and handwritten C. Run from repository root."""
import json
import platform
import re
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HEADER = r"""
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static int64_t add(int64_t a, int64_t b) {
    int64_t n;
    if (__builtin_add_overflow(a,b,&n)) exit(1);
    return n;
}
"""
OWNERS = """
typedef struct {size_t refs, len; const char *bytes;} Text;
static void retain(Text *s) {
    if (s->refs == SIZE_MAX) abort();
    ++s->refs;
}
static void release(Text *s) {
    if (!--s->refs) free(s);
}
static Text *join(const char *a, const char *b) {
    size_t m = strlen(a), n = strlen(b);
    if (m > INT64_MAX || n > INT64_MAX-m || m+n > SIZE_MAX-sizeof(Text)-1) abort();
    Text *s = malloc(sizeof(Text)+m+n+1);
    if (!s) abort();
    char *p = (char *)(s+1);
    memcpy(p,a,m);
    memcpy(p+m,b,n+1);
    *s = (Text){1,m+n,p};
    return s;
}
"""

def cases():
    yield "scalar", Path("examples/direct.arn").read_text(), "", "int64_t result = 42;", 42
    for name, body, native, total in [
        ("loop", "result += i", "result = add(result,i);", 4999950000),
        ("branch", """WHAT IF THIS IS A DREAM i < 50000
            result += 1
        I GUESS NOT
            result += 2""", "result = add(result,i < 50000 ? 1 : 2);", 150000),
        ("record", """STAY HERE p = Pair(x = i, y = 1)
        result += p.x + p.y""", "Pair p = {i,1}; result = add(result,add(p.x,p.y));", 5000050000),
        ("ownership", """STAY HERE text = string.concat("ab", "cd")
        result += bytes.length(bytes.encode(text))""", """
        Text *text = join("ab","cd");
        retain(text);
        release(text);
        retain(text);
        int64_t length = (int64_t)text->len;
        release(text);
        result = add(result,length);
        release(text);""", 400000),
    ]:
        prefix = "WHAT'S IN THIS Pair\n    x: int\n    y: int\n\n" if name == "record" else ""
        types = "typedef struct {int64_t x,y;} Pair;" if prefix else ""
        if name == "ownership":
            types = OWNERS
        yield name, prefix + f"""IT'S SHOWTIME
    LIQUID METAL i = 0
    LIQUID METAL result = 0
    REPEAT i < 100000
        {body}
        i += 1
    TALK TO THE HAND result
""", types, f"""int64_t result = 0;
    for (int64_t i = 0; i < 100000; i = add(i,1)) {{
        {native}
    }}""", total


def run(args):
    p = subprocess.run(args, check=True, capture_output=True, timeout=15)
    if p.stderr:
        raise ValueError(p.stderr)
    return p.stdout


def compare(directory, name, source, types, body, expected):
    mode = "emit-c" if name == "record" else "emit-ir"
    path = directory / "main.arn"
    path.write_text(source)
    codes = {"hand": (HEADER + types + """
int main(void) {
    """ + body + r"""
    printf("%lld\n",(long long)result);
    return 0;
}
""").encode()}
    for key, compiler in zip(("before", "after"), sys.argv[1:]):
        args = [compiler, mode, path]
        codes[key] = run(args)
        if run(args) != codes[key]:
            raise ValueError("unstable C")
    report = {"mode": mode}
    for key, code in codes.items():
        report[key] = {"bytes": len(code)}
        if key != "hand":
            # These fixtures only define main. Exclude runtime helper bodies.
            code = code[code.index(b"int main("):]
            for op, pattern in {"cell_copies": rb"s\d+\.\w = v\d+;",
                                "checked_calls": rb"\bcalc\('",
                                "arc_calls": rb"\barc\([^,\n]+,[01]\);",
                                "cell_branches": rb"if \(s\d+\.i\) goto"}.items():
                report[key][op] = len(re.findall(pattern, code))
    for level in ("-O0", "-O2"):
        for key, code in codes.items():
            binary = directory / key
            path.with_suffix(".c").write_bytes(code)
            run(["cc", "-std=c17", level, path.with_suffix(".c"), "-o", binary])
            report[key][level] = {"binary_bytes": binary.stat().st_size, "ms": []}
        keys = list(codes)
        for trial in range(10):
            for key in keys:
                start = time.perf_counter_ns()
                result = run([directory / key])
                elapsed = (time.perf_counter_ns() - start) / 1e6
                if result != f"{expected}\n".encode():
                    raise ValueError((name, key, result))
                if trial:
                    report[key][level]["ms"].append(round(elapsed, 4))
            keys = keys[1:] + keys[:1]
        for key in codes:
            row = report[key][level]
            row["median"] = statistics.median(row["ms"])
            row["ratio"] = round(row["median"] / report["hand"][level]["median"], 3)
    return report


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: python3 tests/quality.py BEFORE AFTER")
    with tempfile.TemporaryDirectory() as temp:
        results = {case[0]: compare(Path(temp), *case) for case in cases()}
    print(json.dumps({"host": platform.platform(), "cc": run(["cc", "--version"]).decode(),
                      "cases": results}, indent=2))
