#!/bin/sh
set -eu
a=$PWD/build/arnie
sh tests/milestones/0.13.0.sh "$a"
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
f=$d/test.arn
cat > "$f" <<'ARN'
IT'S SHOWTIME
    STAY HERE _, err: IoError? = ioArgument(-1)
    WHAT IF THIS IS A DREAM err != NO CHANCE
        TALK TO THE HAND err == IoError.Argument
    STAY HERE path = string.decode(bytes.fromInt(0))
    WHAT IF THIS IS A DREAM path == NO CHANCE
        ioStatus(1)
    I GUESS NOT
        STAY HERE _, bad = ioRead(path)
        WHAT IF THIS IS A DREAM bad != NO CHANCE
            TALK TO THE HAND bad == IoError.Path
    ioStatus(255)
ARN
rc=0
"$a" run "$f" > "$d/out" || rc=$?
test "$rc" = 255
printf 'AFFIRMATIVE\nAFFIRMATIVE\n' | cmp - "$d/out"
reject() {
    printf "IT'S SHOWTIME\n    %s\n" "$1" > "$f"
    if "$a" check "$f" 2>"$d/log"; then exit 1; fi
    grep -q "$2" "$d/log" || { cat "$d/log"; exit 1; }
}
reject 'STAY HERE _ = ioWrite("x", "y")' E010
reject 'STAY HERE _ = ioRead("x")' E021
reject 'ioStatus()' E021
reject 'STAY HERE data, _ = ioRead("x")' E020
reject 'ioStderr(bytes.encode("x"))' E020
# Merely mentioning a host name must not change SIGPIPE handling for ordinary output.
printf "IT'S SHOWTIME\n    TALK TO THE HAND \"ioArgument\"\n" > "$f"
"$a" emit-c "$f" > "$d/out.c"
if grep -q 'signal(SIGPIPE' "$d/out.c"; then
    echo 'unexpected signal handler in ordinary program' >&2
    exit 1
fi
cat > "$f" <<'ARN'
IT'S SHOWTIME
    STAY HERE err = ioStdout(bytes.encode("hello"))
    WHAT IF THIS IS A DREAM err != NO CHANCE
        WHAT IF THIS IS A DREAM err == IoError.Write
            ioStatus(7)
ARN
"$a" build "$f" -o "$d/pipe"
python3 - "$d/pipe" <<'PY'
import os, subprocess, sys
r, w = os.pipe()
os.close(r)
assert subprocess.run([sys.argv[1]], stdout=w).returncode == 7
os.close(w)
PY
sed -n '/^DO IT LEARN/,/^ARN$/p' tests/milestones/0.13.0.sh | sed '$d' > "$f"
"$a" emit-c "$f" > "$d/out.c"
cc -std=c17 -DARNIE_ARC_STATS "$d/out.c" -o "$d/native"
dd if=/dev/zero of="$d/input" bs=8192 count=4 2>/dev/null
"$d/native" "$d/input" "$d/output" > "$d/log" 2>"$d/stats"
cmp "$d/input" "$d/output"
grep -q ' live=0 live_bytes=0 ' "$d/stats"
# Count full host-name searches independently of wall-clock noise.
cat > "$d/probes.c" <<'C'
#define _DARWIN_C_SOURCE
#define _POSIX_C_SOURCE 200809L
#include <string.h>
static unsigned searches;
static char *measure(const char *s, const char *pattern) {
    if (!strncmp(pattern,"io",2) || !strncmp(pattern,"Io",2)) ++searches;
    return strstr(s,pattern);
}
#define strstr measure
#define main compiler_main
#include "arnie.c"
#undef main
int main(int argc, char **argv) {
    int rc = compiler_main(argc,argv);
    fprintf(stderr,"%u host searches\n",searches);
    return rc || searches != 0;
}
C
cc -std=c17 -Isrc "$d/probes.c" -o "$d/probes"
python3 -B -c 'from tools.bench import names; print(names(4000), end="")' > "$f"
"$d/probes" check "$f"

sh tests/milestones/0.13.1.sh "$a"
reject 'STAY HERE _, _ = ioReadChunk("x", 1)' E010
reject 'STAY HERE _ = ioWriteChunk(1, "x")' E010
reject 'STAY HERE _ = ioClose()' E021
reject 'STAY HERE id, _ = ioWriter("x")' E020
cat > "$f" <<'ARN'
IT'S SHOWTIME
    STAY HERE reader, failure = ioReader("input")
    WHAT IF THIS IS A DREAM failure == NO CHANCE
        STAY HERE _, low = ioReadChunk(reader, -1)
        WHAT IF THIS IS A DREAM low != NO CHANCE
            TALK TO THE HAND low == IoError.Argument
        STAY HERE _, high = ioReadChunk(reader, 65537)
        WHAT IF THIS IS A DREAM high != NO CHANCE
            TALK TO THE HAND high == IoError.Argument
        STAY HERE wrong = ioWriteChunk(reader, bytes.encode("x"))
        WHAT IF THIS IS A DREAM wrong != NO CHANCE
            TALK TO THE HAND wrong == IoError.Argument
        TALK TO THE HAND ioClose(reader) == NO CHANCE
        STAY HERE stale = ioClose(reader)
        WHAT IF THIS IS A DREAM stale != NO CHANCE
            TALK TO THE HAND stale == IoError.Argument
ARN
"$a" emit-c "$f" > "$d/stream.c"
cc -std=c17 -fsanitize=address,undefined "$d/stream.c" -o "$d/stream"
(cd "$d" && ./stream) > "$d/out"
printf 'AFFIRMATIVE\n%.0s' 1 2 3 4 5 | cmp - "$d/out"
