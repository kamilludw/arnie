"""Unicode 17 White_Space boundaries, ownership and allocation growth."""
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
program = r"""LEARN IT WELL WORDS(S: string) [string]
    TAKE IT BACK string.fields(S)

DO IT LEARN IT WELL TRACE(S: string) string
    TALK TO THE HAND S
    TAKE IT BACK string.concat(S, "")

IT'S SHOWTIME
    TALK TO THE HAND string.join(string.fields(TRACE("a b")), TRACE("|"))
    TALK TO THE HAND list.length(string.fields(""))
    TALK TO THE HAND list.length(string.fields(" \t \r\n　"))
    TALK TO THE HAND string.trim("  A  ")
    TALK TO THE HAND string.join(string.split(" a  b ", " "), "|")
    STAY HERE DATA, ERR = ioRead("data")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        STAY HERE S = string.decode(DATA)
        WHAT IF THIS IS A DREAM S != NO CHANCE
            STAY HERE PARTS = WORDS(S)
            TALK TO THE HAND list.length(PARTS)
            TALK TO THE HAND string.join(PARTS, "|")
"""
spaces = [*range(9, 14), 32, 133, 160, 5760, *range(8192, 8203),
          8232, 8233, 8239, 8287, 12288]
kept = "e\u0301\u200b\u200c\u200d\u2060\ufeff\u180e\x00👩🏽‍💻"
data = "\r\n" + "".join(kept + chr(cp) for cp in spaces) + "東京\t "
expected = ("a b\n|\na|b\n0\n0\n A \n|a||b|\n26\n" + (kept + "|") * 25 + "東京\n").encode()

probe = r"""
#undef main
#include <assert.h>
#include <time.h>
int main(void) {
    const char *samples[] = {"cat ", "猫　"};
    for (int j=0; j<2; ++j) {
        size_t width = strlen(samples[j]);
        for (size_t n=4096; n<=16384; n*=2) {
            char *buf = malloc(width*n);
            for (size_t i=0; i<n; ++i) memcpy(buf+i*width,samples[j],width);
            String input = {.bytes=buf,.length=n*width};
            for (int k=0; k<10; ++k) {
                arc_allocations = list_capacity_changes = 0;
                clock_t start = clock();
                List a = text_fields(&input,1,1,0,0);
                assert(a.length == (int64_t)n && arc_allocations == n);
                for (size_t i=0; i<n; ++i) {
                    String *s = ((String **)a.store->items)[i];
                    assert(s->length == 3 && !memcmp(s->bytes,samples[j],3));
                }
                arcList(a,0);
                assert(!arc_live && list_capacity_changes <= 15);
                if (k) printf("%d %zu %zu %.6f\n",j,n,list_capacity_changes,
                              1000.0*(clock()-start)/CLOCKS_PER_SEC);
            }
            free(buf);
        }
    }
}
"""

with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "fields.arn"
    path.write_text("""IT'S SHOWTIME
    TALK TO THE HAND list.length(string . fields ( "a b" ))
""")
    assert subprocess.check_output([compiler, "run", path]) == b"2\n"
    path.write_text(program)
    path.with_name("data").write_bytes(data.encode())
    path.write_bytes(subprocess.check_output([compiler, "fmt", path, "--stdout"]))
    subprocess.run([compiler, "fmt", path, "--check"], check=True)
    c = subprocess.check_output([compiler, "emit-c", path], text=True)
    exe = path.with_suffix("")
    cc = ["cc", "-std=c17", "-x", "c", "-", "-o", exe]
    subprocess.run([*cc, "-O1", "-fsanitize=address,undefined", "-fno-sanitize-recover=all"],
                   input=c, text=True, check=True)
    result = subprocess.run([exe], cwd=d, capture_output=True, check=True)
    assert result.stdout == expected and not result.stderr, result
    for arg, diagnostic in [
        ("", "E021: missing built-in argument"),
        ('"a", "b"', "E021: expected ')' after built-in arguments"),
        ("42", "E010: expected string"),
        ('bytes.encode("a")', "E010: expected string"),
        ("string.decode(bytes.fromInt(255))", "E010: check against NO CHANCE"),
    ]:
        path.write_text(f"IT'S SHOWTIME\n    STAY HERE _ = string.fields({arg})\n")
        bad = subprocess.run([compiler, "check", path], capture_output=True, text=True)
        assert bad.returncode == 1 and diagnostic in bad.stderr, bad

    if "--measure" in sys.argv:
        subprocess.run([*cc, "-O2", "-Dmain=app", "-DARNIE_LIST_STATS"],
                       input=c + probe, text=True, check=True)
        batches = {}
        for line in subprocess.check_output([exe], text=True).splitlines():
            key, ms = line.rsplit(" ", 1)
            batches.setdefault(key, []).append(float(ms))
        assert len(batches) == 6
        for key, values in batches.items():
            assert len(values) == 9
            print(key, statistics.median(values))
