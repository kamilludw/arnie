#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE VALUE, FOUND, ERR = ioLookupEnv("ARNIE_TEST")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND FOUND
        TALK TO THE HAND VALUE
    I GUESS NOT
        TALK TO THE HAND ERR == IoError.Encoding
ARN
"$1" build main.arn -o program 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -Fxq 'main.arn:2:35: E004: expected SCREAMING_SNAKE_CASE, try IO_LOOKUP_ENV' err; then
        echo 'RED: ioLookupEnv rejected before distinguishing empty and absent values'
        exit 1
    fi
    exit 2
}
test ! -s err || exit 2
python3 - <<'PY' || exit 2
import subprocess

for env, expected in [({}, b"NEGATIVE\n\n"),
                      ({b"ARNIE_TEST": b""}, b"AFFIRMATIVE\n\n"),
                      ({b"ARNIE_TEST": b"private\xff"}, b"AFFIRMATIVE\n")]:
    p = subprocess.run(["./program"], env=env, capture_output=True, timeout=5)
    if p.returncode or p.stderr or p.stdout != expected:
        raise SystemExit("unexpected environment lookup result")
PY
