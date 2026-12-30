#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE _, _ = ioReader("main.arn")
ARN
"$1" emit-c main.arn >main.c || exit 2
sed 's/(\*p)->id != id/(++comparisons, (*p)->id != id)/' main.c >counted.c || exit 2
cat >probe.c <<'C' || exit 2
static int comparisons;
#define main program
#include "counted.c"
#undef main
#include <assert.h>
int main(void) {
    String path = {0,"main.arn",8};
    int64_t first = 0;
    for (int n=1; n<=128; n++) {
        IoHandle h = ioReader(&path);
        assert(!h.r1.present);
        if (n == 1) first = h.r0;
        if (n != 8 && n != 32 && n != 128) continue;
        comparisons = 0;
        for (int i=0; i<16; i++) {
            assert(!ioOffset(first).r1.present);
            assert(!ioOffset(h.r0).r1.present);
        }
        printf("%d ",comparisons);
    }
    ioCleanup(0);
}
C
cc -std=c17 probe.c -o probe || exit 2
counts=$(./probe) || exit 2
case "$counts" in
    '144 528 2064 ') echo 'RED: 16 oldest/newest pairs scan 144, 528 and 2064 IDs at 8, 32 and 128 streams'; exit 1 ;;
esac
set -- $counts
[ "$#" = 3 ] && [ "$1" -ge 32 ] && [ "$1" -le 128 ] &&
    [ "$2" -ge 32 ] && [ "$2" -le 192 ] &&
    [ "$3" -ge 32 ] && [ "$3" -le 256 ] || exit 2
exit 0
