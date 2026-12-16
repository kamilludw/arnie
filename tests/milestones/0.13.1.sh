#!/bin/sh
set -eu
a=$1
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat > copy.arn <<'ARN'
DO IT LEARN IT WELL copy() int
    STAY HERE source, first = ioReader("input")
    WHAT IF THIS IS A DREAM first != NO CHANCE
        TAKE IT BACK 2
    STAY HERE target, second = ioWriter("output")
    WHAT IF THIS IS A DREAM second != NO CHANCE
        TAKE IT BACK 3
    STAY HERE empty, zero = ioReadChunk(source, 0)
    WHAT IF THIS IS A DREAM zero != NO CHANCE
        TAKE IT BACK 4
    WHAT IF THIS IS A DREAM bytes.length(empty) != 0
        TAKE IT BACK 5
    WHAT IF THIS IS A DREAM ioWriteChunk(target, empty) != NO CHANCE
        TAKE IT BACK 6
    REPEAT
        STAY HERE data, failure = ioReadChunk(source, 65536)
        WHAT IF THIS IS A DREAM failure != NO CHANCE
            TAKE IT BACK 7
        WHAT IF THIS IS A DREAM bytes.length(data) == 0
            ABORT MISSION
        WHAT IF THIS IS A DREAM ioWriteChunk(target, data) != NO CHANCE
            TAKE IT BACK 8
    WHAT IF THIS IS A DREAM ioClose(target) != NO CHANCE
        TAKE IT BACK 9
    WHAT IF THIS IS A DREAM ioClose(source) != NO CHANCE
        TAKE IT BACK 10
    TAKE IT BACK 0

IT'S SHOWTIME
    ioStatus(copy())
ARN
if ! "$a" check copy.arn 2>log; then
    cat log >&2
    grep -q ':2:.*E019: unknown function' log || exit 2
    echo 'RED: ioReader is unknown in the streaming copier'
    exit 1
fi
"$a" fmt copy.arn --check || exit 2
"$a" emit-c copy.arn >copy.c || exit 2
cat > probe.c <<'C'
#include <stdio.h>
#include <stdlib.h>
static int closes;
static size_t send_chunk(const void *data,size_t size,size_t n,FILE *f) {
    if (n && getenv("SHORT_WRITE")) return n-1;
    return fwrite(data,size,n,f);
}
static int finish(FILE *f) {
    ++closes;
    return fclose(f) || getenv("FAIL_CLOSE");
}
#define fwrite send_chunk
#define fclose finish
#define main generated
#include "copy.c"
#undef main
int main(int argc,char **argv) {
    int rc = generated(argc,argv);
    return closes == 2 ? rc : 11;
}
C
cc -O2 -std=c17 -DARNIE_ARC_STATS probe.c -o copy || exit 2
python3 - <<'PY' || exit 2
import hashlib, os, subprocess, sys

def copy(code=0, **env):
    p = subprocess.Popen(["./copy"], stderr=subprocess.PIPE, env=dict(os.environ, **env))
    _, status, usage = os.wait4(p.pid, 0)
    p.returncode = os.waitstatus_to_exitcode(status)
    log = p.stderr.read()
    if p.returncode != code or b" live=0 live_bytes=0 " not in log:
        raise SystemExit((p.returncode, log))
    return usage.ru_maxrss * (1 if sys.platform == "darwin" else 1024)

peaks = {}
for size in [0, 65539, 1 << 20, 64 << 20]:
    block = bytes(range(256)) * 256
    digest = hashlib.sha256()
    with open("input","wb") as f:
        for i in range(0,size,len(block)):
            data = block[:size-i]
            digest.update(data)
            f.write(data)
    peaks[size] = copy()
    actual = hashlib.sha256()
    with open("output","rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            actual.update(chunk)
    if actual.digest() != digest.digest():
        raise SystemExit("copy mismatch")
print("peak resident bytes", peaks)
if peaks[64 << 20] > peaks[1 << 20] + (4 << 20):
    raise SystemExit("copy memory grew with input")
copy(8, SHORT_WRITE="1")
copy(9, FAIL_CLOSE="1")
PY
