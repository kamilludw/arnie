#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >copy.arn <<'ARN' || exit 2
LEARN IT WELL START() [int]
    TAKE IT BACK [1, 2, 3]

IT'S SHOWTIME
    STAY HERE YS = START()[1..3]
    TALK TO THE HAND YS[1]
ARN
"$1" fmt copy.arn --check || exit 2
"$1" emit-c copy.arn >copy.c 2>err || exit 2
[ ! -s err ] || exit 2
# The source literal is static. Only the two copied slots have heap storage.
awk '
/^static void element_arc\(int type,void \*item,int retain\)\{/ {
    print "static size_t keeps, drops;"
    sub(/{/, "{if (retain) ++keeps; else ++drops;")
    found++
}
{ print }
END { if (found != 1) exit 2 }
' copy.c >counted.c || exit 2
cat >probe.c <<'C' || exit 2
#define main program
#include "counted.c"
#undef main
int main(void) {
    if (program()) return 2;
    printf("%zu %zu\n",keeps,drops);
}
C
cc -std=c17 -DARNIE_ARC_STATS probe.c -o probe || exit 2
./probe >out 2>err || exit 2
grep -q ' live=0 live_bytes=0 ' err || exit 2
if printf '3\n2 2\n' | cmp -s - out; then
    echo 'RED: copying two integers visited both on copy and again on final release'
    exit 1
fi
printf '3\n0 0\n' | cmp - out || exit 2
