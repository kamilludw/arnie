#!/bin/sh
set -u
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >parts.arn <<'ARN' || exit 2
DO IT LEARN IT WELL mark(x: string) string
    TALK TO THE HAND x
    TAKE IT BACK x

IT'S SHOWTIME
    STAY HERE empty = ""
    TALK TO THE HAND "{empty}"
    TALK TO THE HAND "\{{mark("é")}{mark("🦋")}\} {-9223372036854775808} {1 < 2}"
    TALK TO THE HAND "{string.concat("a  #", "{2 + 3}")}"
ARN
cat >gold <<'OUT' || exit 2

é
🦋
{é🦋} -9223372036854775808 AFFIRMATIVE
a  #5
OUT
"$1" check parts.arn 2>err
case $? in
    0) ;;
    1) grep -q 'E006.*interpolation is not implemented yet' err || { cat err; exit 2; }
       echo 'RED: E006 rejects interpolation of an empty string'
       exit 1 ;;
    *) exit 2 ;;
esac
"$1" fmt parts.arn --check || exit 2
"$1" run parts.arn >out && cmp gold out || exit 2
for pair in 'E006|{' 'E006|}' 'E006|{}' 'E006|{1' 'E007|{missing}' 'E010|{NO CHANCE}'; do
    printf "IT'S SHOWTIME\n    TALK TO THE HAND \"%s\"\n" "${pair#*|}" >bad.arn || exit 2
    "$1" check bad.arn 2>err
    [ "$?" = 1 ] && grep -q "${pair%|*}" err || exit 2
done
for n in 10 100 1000; do
    printf "IT'S SHOWTIME\n    STAY HERE x = \"é\"\n    TALK TO THE HAND \"" >many.arn || exit 2
    awk -v n="$n" 'BEGIN {while(n--) printf "{x}"; print "\""}' >>many.arn || exit 2
    awk -v n="$n" 'BEGIN {while(n--) printf "é"; print ""}' >gold || exit 2
    "$1" emit-c many.arn >many.c || exit 2
    cat >probe.c <<'C' || exit 2
#include <string.h>
#include <stdio.h>
static size_t copied;
static void *count_copy(void *p, const void *q, size_t n) {
    copied += n;
    return memcpy(p,q,n);
}
#define memcpy count_copy
#define main program
#include "many.c"
#undef main
int main(void) {
    int result = program();
    fprintf(stderr,"copied=%zu\n",copied);
    return result;
}
C
    cc -std=c17 -DARNIE_ARC_STATS probe.c -o probe || exit 2
    ./probe >out 2>err && cmp gold out || exit 2
    grep -q '^ARC allocations=1 live=0 live_bytes=0 ' err || exit 2
    grep -qx "copied=$((2*n))" err || exit 2
done
