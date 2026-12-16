#!/bin/sh
set -eu
a=${1:-"$PWD/build/arnie"}
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
cd "$d"
cat >many.arn <<'ARN'
IT'S SHOWTIME
    LIQUID METAL first = string.concat("a", "b")
    STAY HERE second = string.concat("cd", "e")
    first = string.concat("fg", "hi")
    TALK TO THE HAND first
    TALK TO THE HAND second
ARN
"$a" emit-c many.arn >many.c
cc -std=c17 -E many.c >plain.c
if grep -Eq 'arc_(live|allocations|bytes|retains|releases)' plain.c; then
    echo 'plain build contains counters' >&2
    exit 1
fi
# Reassignment releases the oldest allocation. Hold both newer joins at exit.
sed -E '/String \*v[0-9]+ = concat/{
    /,2,/!s/(String \*(v[0-9]+) = concat.*;)/\1 arc(\2,1);/
}' many.c >held.c
cat >size.c <<'C'
#define main program
#include "many.c"
#undef main
int main(void) { printf("%zu\n",sizeof(String)); }
C
cc -std=c17 -DARNIE_ARC_STATS size.c -o size
header=$(./size)
cc -std=c17 -DARNIE_ARC_STATS -fsanitize=address,undefined -fno-sanitize-recover=all held.c -o held
status=0
./held >out 2>err || status=$?
test "$status" = 1
printf 'fghi\ncde\n' | cmp - out
test "$(wc -l <err)" -eq 3
grep -Fqx "ARC leak 3:24 [86,110) refs=1 bytes=$((header+4))" err
grep -Fqx "ARC leak 4:13 [123,148) refs=1 bytes=$((header+5))" err
grep -Eqx "ARC allocations=3 live=2 live_bytes=$((2*header+9)) retains=[0-9]+ releases=[0-9]+" err
