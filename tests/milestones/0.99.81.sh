#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
LEARN IT WELL READ(XS: [string]) int
    STAY HERE ITEM = XS[0]
    TAKE IT BACK string.length(ITEM)

LEARN IT WELL SUM(XS: [string], N: int, ACC: int) int
    WHAT IF THIS IS A DREAM N == 0
        TAKE IT BACK ACC
    TAKE IT BACK SUM(XS, N - 1, ACC + READ(XS))

IT'S SHOWTIME
    STAY HERE I = 7
    STAY HERE XS = ["row{I}"]
    HE HAD TO SPLIT
        STAY HERE A = SUM(XS, 2, 0)
        STAY HERE B = SUM(XS, 3, 0)
    TALK TO THE HAND A + B
ARN
"$1" emit-c main.arn >main.c 2>err || exit 2
[ ! -s err ] || exit 2
# Count heap list retains only. ARC counters also make these calls run inline.
awk '
/^static void arcList\(List a, int retain\)/ { active = 1 }
{ print }
active && /if \(!s \|\| !s->refs\) return;/ {
    print "if (retain) puts(\"pin\");"
    active = 0
    found++
}
END { if (found != 1) exit 2 }
' main.c >probe.c || exit 2
cc -std=c17 -DARNIE_ARC_STATS probe.c -o probe || exit 2
./probe >out 2>stats || exit 2
sed '/^pin$/d' out >answer || exit 2
printf '20\n' | cmp - answer || exit 2
counts() {
    [ "$(grep -cx pin out)" = "$1" ] &&
        grep -qx "ARC allocations=1 live=0 live_bytes=0 retains=$2 releases=$3" stats
}
if counts 13 6 7; then
    echo 'RED: five shared reads take 13 list and 6 string retains including construction'
    exit 1
fi
counts 1 1 2 || exit 2
