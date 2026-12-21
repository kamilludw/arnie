#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
printf 'module DEMO\nasset icon.bin\n' >arnie.mod || exit 2
printf '\000\377' >icon.bin || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE DATA = bytes.asset("icon.bin")
    WHAT IF THIS IS A DREAM DATA != NO CHANCE
        TALK TO THE HAND bytes.at(DATA, 1)
ARN
"$1" build main.arn -o demo 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -q 'E007: invalid module manifest' err; then
        echo 'RED: root manifest rejects the embedded icon'
        exit 1
    fi
    exit 2
}
rm icon.bin || exit 2
./demo >actual || exit 2
printf '255\n' >expected || exit 2
cmp expected actual || exit 2
