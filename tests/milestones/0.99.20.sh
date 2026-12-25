#!/bin/sh
set -eu
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE R, OPEN = ioReader("/dev/stdin")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE DATA, ERR = ioReadSome(R, 8)
        WHAT IF THIS IS A DREAM ERR == NO CHANCE
            TALK TO THE HAND DATA == bytes.encode("hi")
        TALK TO THE HAND ioClose(R) == NO CHANCE
ARN
"$1" build main.arn -o reader || exit 2
status=0
python3 - <<'PY' || status=$?
import subprocess
import sys

with subprocess.Popen(["./reader"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                      stderr=subprocess.PIPE) as p:
    try:
        p.stdin.write(b"hi")
        p.stdin.flush()
        blocked = False
        try:
            p.wait(timeout=3)
        except subprocess.TimeoutExpired:
            blocked = True
        # Closing the writer must release the affected reader with correct data.
        out, err = p.communicate(timeout=3)
        if p.returncode or err or out != b"AFFIRMATIVE\nAFFIRMATIVE\n":
            sys.exit(2)
        if blocked:
            sys.exit(42)
    finally:
        if p.poll() is None:
            p.kill()
PY
case "$status" in
    0) exit 0 ;;
    42) echo 'RED: ioReadSome waited for pipe closure after two of eight bytes'; exit 1 ;;
    *) exit 2 ;;
esac
