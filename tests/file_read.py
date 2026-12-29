"""Exercise ioRead in emitted C with ARC, exact allocator accounting and real pipes."""
from pathlib import Path
import subprocess
import sys
import tempfile

from small_allocations import meter

source = """IT'S SHOWTIME
    STAY HERE DATA, ERR = ioRead("data")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        WHAT IF THIS IS A DREAM ioStdout(DATA) != NO CHANCE
            ioStatus(1)
    I GUESS NOT
        ioStatus(2)
"""

hooks = r"""
#include <stdio.h>
static char sample[32769];
static int mode, calls, closes;
static void write_data(size_t n) {
    FILE *out = fopen("data","wb");
    assert(out && fwrite(sample,1,n,out)==n && !fclose(out));
}
static size_t receive(void *p, size_t size, size_t n, FILE *f) {
    if (!calls++) {
        if (mode==1) write_data(sizeof sample);
        if (mode==2) write_data(4);
    }
    if (mode==3 && n>17) n=17;
    if (mode==4) {
        if (calls>1) return 0;
        if (n>9) n=9;
    }
    return fread(p,size,n,f);
}
static int observed_close(FILE *f) {
    ++closes;
    return fclose(f) || mode==5;
}
#define fclose observed_close
#define fread receive
#define ferror(f) (ferror(f) || (mode==4 && (calls>1 || feof(f))))
#define main arnie_program
"""

probe = r"""
#undef main
int main(void) {
    for (size_t i=0; i<sizeof sample; i++) sample[i]=(char)i;
    String path = {.bytes="data",.length=4};
    startSmall();
    for (mode=0; mode<=5; ++mode) {
        size_t sizes[] = {0,1,7,8,71,72,8191,8192,8193,16383,16384,16385,32769};
        for (size_t i=0; i<sizeof sizes/sizeof *sizes; ++i) {
            size_t n = sizes[i];
            write_data(n);
            calls=closes=0;
            size_t before=live;
            peak=before;
            IoResult result=ioRead(&path);
            assert(closes==1);
            if (mode==4 || mode==5) {
                assert(result.r1.present && equalIoError(result.r1.value,ioReadError.value));
                assert(result.r0==&ioEmpty && live==before && !arc_live);
                continue;
            }
            if (mode==1) n=sizeof sample;
            if (mode==2) n=4;
            String *s=result.r0;
            assert(!result.r1.present && s->length==n && !memcmp(s->bytes,sample,n));
            assert(!s->bytes[n] && s->refs==1 && arc_live==1);
            size_t size=sizeof *s+n+1;
            if (!mode && n>=8191) assert(peak==before+size);
#ifdef ARNIE_ARC_STATS
            assert(arc_head==s && s->size==size && arc_bytes==size);
#endif
            arc(s,1);
            arc(s,0);
            assert(s->refs==1);
            arc(s,0);
            assert(!arc_live);
#ifdef ARNIE_ARC_STATS
            assert(!arc_head && !arc_bytes);
#endif
        }
    }
    finishSmall();
    assert(!live);
}
"""


def check(compiler, root):
    path = root / "main.arn"
    path.write_text(source)
    def emit(*args):
        return subprocess.check_output([compiler, *args, path], text=True)
    for text, diagnostic in [
        (source.replace('"data"', '1'), 'E010'),
        (source.replace("ERR == NO CHANCE", "AFFIRMATIVE"), 'E010'),
        ("""LEARN IT WELL PURE() int
    STAY HERE _, _ = ioRead("data")
    TAKE IT BACK 1

IT'S SHOWTIME
    TALK TO THE HAND PURE()
""", 'E018'),
    ]:
        path.write_text(text)
        p = subprocess.run([compiler, "emit-c", path], capture_output=True, text=True)
        assert p.returncode == 1 and diagnostic in p.stderr and not p.stdout, p
    path.write_text(r"""COME OVER AND FIND OUT "bytes"
    STAY HERE CONTENT = bytes.encode("a\0b")
    NO FEAR ioFixture("ok", CONTENT, 1, -1, NEGATIVE) == NO CHANCE
    NO FEAR ioFixture("fail", CONTENT, 0, 2, NEGATIVE) == NO CHANCE
    NO FEAR ioFixture("close", CONTENT, 0, -1, AFFIRMATIVE) == NO CHANCE
    STAY HERE DATA, ERR = ioRead("ok")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        NO FEAR DATA == CONTENT
    I GUESS NOT
        NO FEAR NEGATIVE
    REPEAT NAME in ["fail", "close"]
        STAY HERE _, ISSUE = ioRead(NAME)
        WHAT IF THIS IS A DREAM ISSUE != NO CHANCE
            NO FEAR ISSUE == IoError.Read
        I GUESS NOT
            NO FEAR NEGATIVE
""")
    assert "1 passed, 0 failed" in emit("test")
    path.write_text(source)
    assert emit("fmt", "--stdout") == source
    assert not emit("fmt", "--check")
    code = emit("emit-c")
    assert emit("emit-c") == code
    exe = root / "read"
    for flags in ([], ["-DARNIE_ARC_STATS"]):
        unit = "#define _POSIX_C_SOURCE 200809L\n" + meter + hooks + code + probe
        subprocess.run(["cc", "-std=c17", "-fsanitize=address,undefined",
                        "-fno-sanitize-recover=all", *flags, "-x", "c", "-", "-o", exe],
                       input=unit, text=True, check=True)
        subprocess.run([exe], cwd=root, check=True, timeout=30)
    (root / "data").unlink()
    subprocess.run([compiler, "build", path, "-o", exe], check=True)
    missing = subprocess.run([exe], cwd=root, capture_output=True)
    assert missing.returncode == 2 and not missing.stdout and not missing.stderr
    (root / "data").symlink_to("/dev/stdin")
    data = bytes(range(256))*128 + b"\0"
    p = subprocess.run([exe], cwd=root, input=data, capture_output=True, timeout=15)
    assert p.returncode == 0 and p.stdout == data and not p.stderr, p.returncode


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        check(sys.argv[1], Path(tmp))
