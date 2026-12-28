#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
LEARN IT WELL PARTS() int
    TAKE IT BACK list.length(string.split("alphaabcdefghijklmnopqbeta", "abcdefghijklmnopq"))

IT'S SHOWTIME
    TALK TO THE HAND PARTS() + PARTS()
ARN
"$1" fmt main.arn --check || exit 2
"$1" emit-c main.arn >main.c 2>err || exit 2
[ ! -s err ] || exit 2
# A 17-byte separator exercises the runtime's measured KMP path.
sed 's/return arc_report();/fprintf(stderr,"steps=%zu%c",match_steps,10); return arc_report();/' main.c >probe.c || exit 2
cc -std=c17 -DARNIE_MATCH_STATS -DARNIE_LIST_STATS -DARNIE_ARC_STATS probe.c -o probe || exit 2
./probe >out 2>err || exit 2
printf '4\n' | cmp - out || exit 2
if [ "$(cat err)" = 'LIST copied_bytes=0 capacity_changes=4
steps=80
ARC allocations=4 live=0 live_bytes=0 retains=4 releases=8' ]; then
    echo 'RED: two constant splits took 80 matcher steps, four list growths and four ARC allocations'
    exit 1
fi
[ "$(cat err)" = 'LIST copied_bytes=0 capacity_changes=0
steps=0
ARC allocations=0 live=0 live_bytes=0 retains=0 releases=0' ] || exit 2
