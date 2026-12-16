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
