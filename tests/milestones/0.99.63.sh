#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >keys.arn <<'ARN' || exit 2
IT'S SHOWTIME
    LIQUID METAL M: {string: int} = {}
    REPEAT map.length(M) < 1000
        STAY HERE I = map.length(M)
        M = map.put(M, "{I}", I)
    TALK TO THE HAND map.length(M)
ARN
"$1" emit-c keys.arn >keys.c 2>err || exit 2
[ ! -s err ] || exit 2
cc -std=c17 -DARNIE_MAP_STATS keys.c -o keys || exit 2
./keys >out 2>stats || exit 2
printf '1000\n' | cmp - out || exit 2
if printf 'growths=9 probes=31883 max_probe=206\n' | cmp -s - stats; then
    echo 'RED: inserting 1000 decimal string keys took 31883 probes with a longest run of 206'
    exit 1
fi
awk 'NR != 1 || !/^growths=9 probes=[0-9]+ max_probe=[0-9]+$/ { exit 2 }
     { split($2,p,"="); split($3,m,"="); if (p[2] < 2000 || p[2] > 10000 || m[2] < 1 || m[2] > 100) exit 2 }
     END { if (!NR) exit 2 }' stats || exit 2
