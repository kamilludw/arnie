#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE DATA, ERR = ioRead("data")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND bytes.length(DATA)
    I GUESS NOT
        ioStatus(1)
ARN
dd if=/dev/zero of=data bs=8192 count=1 2>/dev/null || exit 2
"$1" fmt main.arn --check || exit 2
"$1" emit-c main.arn >main.c 2>err || exit 2
[ ! -s err ] || exit 2
cat >probe.c <<'C' || exit 2
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdlib.h>
static void *observe(void *p, size_t size) {
    if (size >= 8192) fputc(p ? 'R' : 'M',stderr);
    return realloc(p,size);
}
#define malloc(n) observe(NULL,n)
#define realloc(p,n) observe(p,n)
#include "main.c"
C
cc -std=c17 probe.c -o probe || exit 2
./probe >out 2>err || exit 2
printf '8192\n' | cmp - out || exit 2
case "$(cat err)" in
    MRM)
        echo 'RED: ioRead grew an 8192-byte buffer and allocated a second full-size result'
        exit 1 ;;
    M) exit 0 ;;
    *) exit 2 ;;
esac
