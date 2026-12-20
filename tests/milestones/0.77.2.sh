#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    TALK TO THE HAND ioClean("/../../a//./b/../")
    TALK TO THE HAND ioClean("a/../../b")
ARN
"$1" run main.arn >out 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -qx 'main.arn:2:22: E004: expected SCREAMING_SNAKE_CASE, try IO_CLEAN' err; then
        echo 'RED: compiler rejects ioClean for absolute and relative parents'
        exit 1
    fi
    exit 2
}
test ! -s err || exit 2
printf '/a\n../b\n' | cmp - out || exit 2
