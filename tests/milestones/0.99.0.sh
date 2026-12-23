#!/bin/sh
set -eu
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
mkdir bin package || exit 2
cp "$1" package/arnie && ln package/arnie bin/arnie || exit 2
ln -s bin/arnie current || exit 2
cat >hello.arn <<'ARN' || exit 2
IT'S SHOWTIME
    TALK TO THE HAND "Ready"
ARN
# A separate file containing identical bytes is an ordinary output.
cp bin/arnie app && bin/arnie build hello.arn -o app || exit 2
./app >out && printf 'Ready\n' | cmp - out || exit 2
for target in bin/arnie package/arnie current; do
    status=0
    bin/arnie build hello.arn -o "$target" >out 2>err || status=$?
    if [ "$status" = 0 ] && [ ! -s out ] && [ ! -s err ] && "./$target" >out &&
            printf 'Ready\n' | cmp - out; then
        echo 'RED: native build replaces the installed compiler or its alias'
        exit 1
    fi
    [ "$status" = 2 ] && [ ! -s out ] && grep -q 'invalid output path' err || exit 2
    [ -L current ] && [ bin/arnie -ef package/arnie ] && cmp "$1" bin/arnie || exit 2
done
