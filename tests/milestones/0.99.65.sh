#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >grow.arn <<'ARN' || exit 2
IT'S SHOWTIME
    LIQUID METAL XS: [int] = []
    REPEAT list.length(XS) < 128
        XS = list.append(XS, list.length(XS))
    TALK TO THE HAND XS[127]
ARN
"$1" fmt grow.arn --check || exit 2
"$1" emit-c grow.arn >grow.c 2>err || exit 2
[ ! -s err ] || exit 2
# Count only operations on heap storage, after the null and static checks.
awk '
/^static void arcList\(List a, int retain\)/ {
    print "static size_t increments, decrements;"
    inside = 1
}
{ print }
inside && /if \(!s \|\| !s->refs\) return;/ {
    print "if (retain) ++increments; else ++decrements;"
    inside = 0
    found++
}
END { if (found != 1) exit 2 }
' grow.c >counted.c || exit 2
cat >probe.c <<'C' || exit 2
#define main program
#include "counted.c"
#undef main
int main(void) {
    if (program()) return 2;
    fprintf(stderr,"%zu %zu\n",increments,decrements);
}
C
cc -std=c17 probe.c -o probe || exit 2
./probe >out 2>err || exit 2
printf '127\n' | cmp - out || exit 2
if printf '255 256\n' | cmp -s - err; then
    echo 'RED: 128 direct appends needed 255 list retains and 256 releases'
    exit 1
fi
printf '0 1\n' | cmp - err || exit 2
