#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >wide.arn <<'ARN' || exit 2
WHAT'S IN THIS PACKET
    DATA: bytes
    LEFT: bytes
    RIGHT: bytes
    TOP: bytes
    BOTTOM: bytes
    FRONT: bytes
    BACK: bytes
    EXTRA: bytes

LEARN IT WELL READ(P: PACKET, EARLY: bool) int
    WHAT IF THIS IS A DREAM EARLY
        TAKE IT BACK bytes.length(P.DATA)
    TAKE IT BACK bytes.at(P.DATA, 1)

LEARN IT WELL KEEP(P: PACKET) bytes
    TAKE IT BACK P.DATA

IT'S SHOWTIME
    STAY HERE B = bytes.concat(bytes.encode("a"), bytes.encode("b"))
    STAY HERE P = PACKET(DATA = B, LEFT = B, RIGHT = B, TOP = B, BOTTOM = B, FRONT = B, BACK = B, EXTRA = B)
    LIQUID METAL I = 0
    LIQUID METAL TOTAL = 0
    REPEAT I < 100
        TOTAL += READ(P, I < 50)
        I += 1
    TALK TO THE HAND TOTAL
    TALK TO THE HAND bytes.at(KEEP(P), 0)
ARN
sed -e '/^    LEFT:/,/^    EXTRA:/d' -e 's/DATA = B, .*/DATA = B)/' wide.arn >narrow.arn || exit 2
for size in narrow wide; do
    "$1" emit-c "$size.arn" >main.c 2>err || exit 2
    [ ! -s err ] && [ -s main.c ] || exit 2
    cc -std=c17 -DARNIE_ARC_STATS main.c -o main || exit 2
    ./main >out 2>"$size.stats" || exit 2
    printf '5000\n97\n' | cmp - out || exit 2
done
counts() {
    grep -qx "ARC allocations=1 live=0 live_bytes=0 retains=$1 releases=$2" narrow.stats &&
    grep -qx "ARC allocations=1 live=0 live_bytes=0 retains=$3 releases=$4" wide.stats
}
if counts 104 105 818 819; then
    echo 'RED: 100 reads and a field return retain/release 104/105 (one field), 818/819 (eight fields)'
    exit 1
fi
# One local buffer, one reference per field and one escaped result.
counts 3 4 10 11 || exit 2
