#!/bin/sh
set -u
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cp "$1" compiler && ln compiler installed || exit 2
printf '%s\n' '#!/bin/sh' 'touch called' 'exit 99' >cc && chmod +x cc || exit 2
export PATH="$PWD:$PATH"
cat >original <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE COUNT: int = NEGATIVE
    TALK TO THE HAND COUNT
ARN
cp original sample.arn || exit 2
status=0
./compiler check sample.arn --json >out 2>expected || status=$?
[ "$status" = 1 ] && [ ! -s out ] && grep -q '"code":"E010"' expected || exit 2
status=0
./compiler build sample.arn -o installed --json >out 2>err || status=$?
[ ! -e called ] && [ ! -s out ] && [ compiler -ef installed ] &&
    cmp "$1" compiler && cmp original sample.arn || exit 2
if [ "$status" = 2 ] && grep -q '^usage: arnie check FILE ' err; then
    echo 'RED: build --json reports usage instead of E010 for a compiler alias'
    exit 1
fi
[ "$status" = 1 ] && cmp expected err || exit 2
