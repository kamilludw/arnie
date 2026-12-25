#!/bin/sh
set -eu
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
LEARN IT WELL FAIL(S: string) int
    trap(S)

IT'S SHOWTIME
    HE HAD TO SPLIT
        STAY HERE A = FAIL("left")
        STAY HERE B = FAIL("right")
    TALK TO THE HAND A + B
ARN
"$1" emit-c main.arn >main.c || exit 2
# Pause the first reporter just before exit, as if it had been descheduled.
cat >pause.h <<'C' || exit 2
#define _POSIX_C_SOURCE 200809L
#include <stdatomic.h>
#include <stdlib.h>
#include <time.h>
static _Noreturn void delayed_exit(int status) {
    static atomic_flag first = ATOMIC_FLAG_INIT;
    if (!atomic_flag_test_and_set(&first))
        nanosleep(&(struct timespec){0,100000000},NULL);
    exit(status);
}
#define exit delayed_exit
C
cc -std=c17 -include pause.h main.c -o app || exit 2
status=0
ARNIE_TASK_TRACE=0 ./app >out 2>err || status=$?
[ "$status" = 1 ] && [ ! -s out ] || exit 2
prefix='main.arn:2:5: trap: '
if printf '%sleft\n' "$prefix" | cmp -s - err || printf '%sright\n' "$prefix" | cmp -s - err; then
    exit 0
fi
if [ "$(grep -Fo "$prefix" err | wc -l)" -eq 2 ] && grep -q left err && grep -q right err; then
    cat err >&2
    echo 'RED: both tasks wrote a fatal diagnostic before process exit'
    exit 1
fi
exit 2
