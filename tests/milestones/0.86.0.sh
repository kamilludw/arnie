#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
mkdir -p prefix/bin && install -m 755 "$1" prefix/bin/arnie || exit 2
printf "IT'S SHOWTIME\n    TALK TO THE HAND 42\n" >main.arn || exit 2
printf "IT'S SHOWTIME\n    TALK TO THE HAND UNKNOWN\n" >bad.arn || exit 2
status=0
prefix/bin/arnie build bad.arn -o bad 2>err || status=$?
[ "$status" = 1 ] && [ ! -e bad ] && grep -Eq 'unknown local|unknown name UNKNOWN' err || exit 2
# An inherited deployment setting must not lower the floor.
MACOSX_DEPLOYMENT_TARGET=14.0 prefix/bin/arnie build main.arn -o app || exit 2
./app >out && printf '42\n' | cmp - out || exit 2
for binary in app prefix/bin/arnie; do
    [ "$(lipo -archs "$binary")" = arm64 ] || exit 2
    otool -l "$binary" >commands || exit 2
    min=$(awk '$1 == "minos" {print $2}' commands) || exit 2
    [ -n "$min" ] || exit 2
    if [ "$min" != 15.0 ]; then
        echo "RED: $binary targets macOS $min instead of 15.0"
        exit 1
    fi
done
