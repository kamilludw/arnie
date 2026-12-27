#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >insert.arn <<'ARN' || exit 2
IT'S SHOWTIME
    LIQUID METAL M: {string: int} = {}
    REPEAT map.length(M) < 5
        STAY HERE I = map.length(M)
        M = map.put(M, "{I}", I)
    REPEAT K, V in M
        TALK TO THE HAND "{K} {V}"
ARN
"$1" fmt insert.arn --check || exit 2
"$1" emit-c insert.arn >insert.c 2>err || exit 2
[ ! -s err ] || exit 2
# One byte per key. Count visits to the hash loop and explicit value copies.
awk '
/hash = hash\*33/ { sub(/hash = hash/, "++visits, hash = hash"); hashes++ }
/if \(prefix\) memcpy\(s->items,/ { print "    copied += prefix*width;"; copies++ }
{ print }
END { if (hashes != 1 || copies != 1) exit 2 }
' insert.c >counted.c || exit 2
cat >probe.c <<'C' || exit 2
#include <stddef.h>
static size_t visits, copied;
#define main program
#include "counted.c"
#undef main
int main(void) {
    if (program()) return 2;
    printf("%zu %zu\n",visits,copied);
}
C
cc -std=c17 -DARNIE_ARC_STATS probe.c -o probe || exit 2
./probe >out 2>err || exit 2
grep -q ' live=0 live_bytes=0 ' err || exit 2
if printf '0 0\n1 1\n2 2\n3 3\n4 4\n13 32\n' | cmp -s - out; then
    echo 'RED: five one-byte keys took 13 hash visits and copied 32 value bytes'
    exit 1
fi
# Five new keys and four existing keys reindexed once on growth.
printf '0 0\n1 1\n2 2\n3 3\n4 4\n9 0\n' | cmp - out || exit 2
