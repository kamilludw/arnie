"""Time parsing, execution of parsed ops and complete generated regex calls."""
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import slow, stats

if len(sys.argv) != 3:
    sys.exit("usage: regex_first_pair.py BASELINE CANDIDATE")

source = """IT'S SHOWTIME
    TALK TO THE HAND list.length(string.regex("a", "(a)"))
    TALK TO THE HAND list.length(string.regexAll("a", "(a)", 1))
"""
probe = r"""
#undef main
#include <assert.h>
#include <time.h>
int main(int argc, char **argv) {
    assert(argc == 2);
    const char *mode = argv[1];
    char data[1024];
    int late = !strcmp(mode,"late"), miss = !strcmp(mode,"miss");
    memset(data,late || miss ? 'b' : 'a',sizeof data);
    if (late) data[sizeof data-1] = 'a';
    String input = {0,data,sizeof data}, pattern = {0,"(a)",3};
    int parse = !strcmp(mode,"parse"), limit = !strcmp(mode,"all16") ? 16 :
        (!strcmp(mode,"all1") ? 1 : 0);
    int (*volatile parser)(String *,RxOp *,int *) = rx_parse;
#ifndef PREPARSED
    RxOp ops[RX_LIMIT];
    int groups = 0, count;
#endif
    count = parser(&pattern,ops,&groups);
    assert(count == 3 && groups == 1);
    struct timespec start, end;
    assert(!clock_gettime(CLOCK_MONOTONIC,&start));
    if (parse) {
        for (int i=0; i<500000; ++i) {
            groups = 0;
            count = parser(&pattern,ops,&groups);
            assert(count == 3 && groups == 1 && ops[0].kind == RX_SAVE &&
                   ops[0].value == 2 && ops[1].kind == RX_CHAR && ops[1].value == 'a' &&
                   ops[2].kind == RX_SAVE && ops[2].value == 3);
        }
    } else {
        for (int i=0; i<2048; ++i) {
            List result = limit ? text_regex_all(&input,&pattern,limit) :
                                  text_regex(&input,&pattern);
            assert(result.length == (miss ? 0 : limit ? 4*limit : 4));
            for (int j=0; j<result.length; ++j) {
                int64_t offset = ((int64_t *)result.store->items)[j];
                assert(offset == (late ? 1023 : j/4) + j%2);
            }
            arcList(result,0);
        }
    }
    assert(!clock_gettime(CLOCK_MONOTONIC,&end));
    printf("%.6f\n",1000.0*(end.tv_sec-start.tv_sec)+(end.tv_nsec-start.tv_nsec)/1e6);
}
"""


def build(driver, path, parsed):
    code = subprocess.check_output([driver, "emit-c", path], text=True)
    if parsed:
        # Lift the local operation buffer and parse once before starting the timer.
        local = "    RxOp ops[RX_LIMIT];\n    int groups = 0, count = rx_parse(pattern,ops,&groups);"
        assert local in code
        code = code.replace(local, "")
        pos = code.index("static List text_regex")
        code = code[:pos] + """#define PREPARSED 1
static RxOp ops[RX_LIMIT];
static int groups, count;
""" + code[pos:]
    exe = path.with_suffix(".parsed" if parsed else ".full")
    subprocess.run(["cc", "-std=c17", "-O2", "-Dmain=program", "-x", "c", "-", "-o", exe],
                   input=code + probe, text=True, check=True)
    return exe


with tempfile.TemporaryDirectory() as d:
    paths = [Path(d) / f"test{i}.arn" for i in range(2)]
    for path in paths:
        path.write_text(source)
    for parsed in (False, True):
        programs = [build(driver, path, parsed) for driver, path in zip(sys.argv[1:], paths)]
        for mode in (["early", "late", "miss"] if parsed else ["parse", "early", "all1", "all16"]):
            samples = [[], []]
            for pair in range(10):
                for side in (pair % 2, 1 - pair % 2):
                    p = subprocess.run([programs[side], mode], capture_output=True,
                                       text=True, timeout=20, check=True)
                    assert not p.stderr and float(p.stdout) > 0, p
                    if pair:
                        samples[side].append(float(p.stdout))
            before, after = map(stats, samples)
            print("execution" if parsed else "full", mode, before, after,
                  "warning", slow(before, after), flush=True)
