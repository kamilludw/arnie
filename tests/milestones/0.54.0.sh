#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
DO IT LEARN IT WELL CANCEL(H: int) int
    STAY HERE ISSUE = ioClose(H)
    WHAT IF THIS IS A DREAM ISSUE != NO CHANCE
        WHAT IF THIS IS A DREAM ISSUE == IoError.Argument
            TAKE IT BACK -1
    TAKE IT BACK 99

DO IT LEARN IT WELL OUTER(H: int) int
    TALK TO THE HAND H
    STAY HERE N, C, E = ioWithStream("inner", AFFIRMATIVE, CANCEL)
    WHAT IF THIS IS A DREAM E == NO CHANCE
        TALK TO THE HAND N
        WHAT IF THIS IS A DREAM C != NO CHANCE
            TALK TO THE HAND C == IoError.Write
            TAKE IT BACK 7
    TAKE IT BACK 99

DO IT LEARN IT WELL SAVE(H: int) int
    STAY HERE ISSUE = ioWriteChunk(H, bytes.encode("abc"))
    WHAT IF THIS IS A DREAM ISSUE != NO CHANCE
        TAKE IT BACK 99
    TAKE IT BACK 42

IT'S SHOWTIME
    STAY HERE N, C, E = ioWithStream("saved", AFFIRMATIVE, SAVE)
    WHAT IF THIS IS A DREAM E == NO CHANCE
        TALK TO THE HAND N
        TALK TO THE HAND C == NO CHANCE
    STAY HERE M, CLOSE, OPEN = ioWithStream("saved", NEGATIVE, OUTER)
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        TALK TO THE HAND M
        WHAT IF THIS IS A DREAM CLOSE != NO CHANCE
            TALK TO THE HAND CLOSE == IoError.Read
    STAY HERE _, _, FAILED = ioWithStream("missing", NEGATIVE, OUTER)
    WHAT IF THIS IS A DREAM FAILED != NO CHANCE
        TALK TO THE HAND FAILED == IoError.Open
ARN
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -Fxq 'main.arn:10:25: E004: expected SCREAMING_SNAKE_CASE, try IO_WITH_STREAM' err; then
        echo 'RED: ioWithStream rejected before nested cleanup'
        exit 1
    fi
    exit 2
}
"$1" fmt main.arn --check || exit 2
# Actually close every stream, injecting failures for the nested pair only.
cat >probe.c <<'C' || exit 2
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
static int checked_close(FILE *file) {
    static int count;
    printf("close %d\n", ++count);
    int result = fclose(file);
    return count == 1 ? result : EOF;
}
#define fclose checked_close
#include "main.c"
C
cc -std=c17 probe.c -o run || exit 2
./run >actual || exit 2
printf 'close 1\n42\nAFFIRMATIVE\n2\nclose 2\n-1\nAFFIRMATIVE\nclose 3\n7\nAFFIRMATIVE\nAFFIRMATIVE\n' >want || exit 2
cmp want actual || exit 2
printf abc | cmp - saved || exit 2
