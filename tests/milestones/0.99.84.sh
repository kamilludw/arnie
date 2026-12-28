#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    TALK TO THE HAND string.replace("café", "x", "y")
    TALK TO THE HAND string.replace("café", "é", "e")
ARN
"$1" emit-c main.arn >main.c 2>err || exit 2
[ ! -s err ] || exit 2
# Measure the complete result allocation, including its instrumented header.
awk '
{ print }
/arc_bytes \+= size;/ { print "printf(\"bytes=%zu\\n\",size);"; found++ }
END { if (found != 1) exit 2 }
' main.c >probe.c || exit 2
cc -std=c17 -DARNIE_ARC_STATS probe.c -o probe || exit 2
./probe >out 2>stats || exit 2
if printf 'bytes=78\ncafé\nbytes=77\ncafe\n' | cmp -s - out &&
    grep -qx 'ARC allocations=2 live=0 live_bytes=0 retains=0 releases=2' stats; then
    echo 'RED: a replacement miss allocates 78 result bytes alongside the changed result’s 77'
    exit 1
fi
printf 'café\nbytes=77\ncafe\n' | cmp - out || exit 2
grep -qx 'ARC allocations=1 live=0 live_bytes=0 retains=0 releases=1' stats || exit 2
