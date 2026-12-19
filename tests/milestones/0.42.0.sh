#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    TALK TO THE HAND random.at(0, 0)
    TALK TO THE HAND random.at(0, 1)
    TALK TO THE HAND random.at(0, 2)
    TALK TO THE HAND random.entropy() == NO CHANCE
    TALK TO THE HAND random.at(0, 0)
ARN
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -qx 'main.arn:2:22: E004: expected SCREAMING_SNAKE_CASE, try RANDOM' err; then
        echo 'RED: compiler rejects random.at before the first seed-zero draw'
        exit 1
    fi
    exit 2
}
# Force the OS read to fail in the emitted translation only.
sed -e 's/getentropy(.*)/(-1)/' -e 's/getrandom(.*)/(-1)/' main.c >failed.c || exit 2
cc -std=c17 -O2 failed.c -o failed || exit 2
./failed >out 2>err || exit 2
printf '%s\n' 8147104208329303767 3980143261097177850 243808509735772839 AFFIRMATIVE 8147104208329303767 >expected || exit 2
test ! -s err && cmp expected out || exit 2
