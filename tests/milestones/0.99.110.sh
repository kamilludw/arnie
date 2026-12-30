#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE A = random.entropy()
    STAY HERE B = random.entropy()
    WHAT IF THIS IS A DREAM A != NO CHANCE
        TALK TO THE HAND A
    WHAT IF THIS IS A DREAM B != NO CHANCE
        TALK TO THE HAND B
ARN
"$1" emit-c main.arn >main.c || exit 2
cat >probe.c <<'C' || exit 2
#include <stdint.h>
#include <sys/random.h>
#include <stdio.h>
#include <string.h>
static int source(void *out, size_t n) {
    static uint64_t word = 3;
    if (!n || n > 256 || n % sizeof word) return -1;
    fputc('+',stderr);
    for (size_t i=0; i<n; i+=sizeof word, word+=2)
        memcpy((char *)out+i,&word,sizeof word);
    return 0;
}
#define getentropy source
#include "main.c"
C
cc -std=c17 -O2 probe.c -o probe || exit 2
./probe >out 2>calls || exit 2
printf '1\n2\n' | cmp - out || exit 2
case $(cat calls) in
    '++') echo 'RED: two disjoint entropy draws required two getentropy calls'; exit 1 ;;
    '+') exit 0 ;;
    *) exit 2 ;;
esac
