#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE R, OPEN = ioReader("in")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE W, START = ioWriter("out")
        WHAT IF THIS IS A DREAM START == NO CHANCE
            STAY HERE ERR = ioGunzip(R, W, 1024, 3)
            WHAT IF THIS IS A DREAM ERR != NO CHANCE
                TALK TO THE HAND ERR == IoError.Encoding
            I GUESS NOT
                TALK TO THE HAND "ok"
            TALK TO THE HAND ioClose(W) == NO CHANCE
        TALK TO THE HAND ioClose(R) == NO CHANCE
ARN
"$1" build main.arn -o program 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -Fxq 'main.arn:6:29: E004: expected SCREAMING_SNAKE_CASE, try IO_GUNZIP' err; then
        echo 'RED: ioGunzip unavailable for bounded reference gzip decoding'
        exit 1
    fi
    exit 2
}
python3 -c 'import gzip; open("in", "wb").write(gzip.compress(b"abc"))' || exit 2
./program >actual || exit 2
printf 'ok\nAFFIRMATIVE\nAFFIRMATIVE\n' >expected || exit 2
cmp expected actual || exit 2
printf abc >raw || exit 2
cmp raw out || exit 2
python3 -c 'from pathlib import Path; p = Path("in"); p.write_bytes(p.read_bytes()[:-1])' || exit 2
./program >actual || exit 2
printf 'AFFIRMATIVE\nAFFIRMATIVE\nAFFIRMATIVE\n' >expected || exit 2
cmp expected actual || exit 2
