#!/bin/sh
set -eu
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >probe.h <<'C' || exit 2
#include <pthread.h>
#include <stdint.h>
#include <stdlib.h>
static void emergency(void) {
    pthread_t t = pthread_self();
    uintptr_t bottom = (uintptr_t)pthread_get_stackaddr_np(t) - pthread_get_stacksize_np(t);
    if ((uintptr_t)__builtin_frame_address(0) < bottom + 65536) exit(77);
}
C
missing=
for fn in COUNT LEFT; do
    cat >main.arn <<ARN || exit 2
LEARN IT WELL COUNT(N: int) int
    WHAT IF THIS IS A DREAM N == 0
        TAKE IT BACK 0
    TAKE IT BACK 1 + COUNT(N - 1)

LEARN IT WELL LEFT(N: int) int
    WHAT IF THIS IS A DREAM N == 0
        TAKE IT BACK 0
    TAKE IT BACK 1 + RIGHT(N - 1)

LEARN IT WELL RIGHT(N: int) int
    TAKE IT BACK 1 + LEFT(N - 1)

LEARN IT WELL LOOP(N: int) int
    WHAT IF THIS IS A DREAM N == 0
        TAKE IT BACK 42
    TAKE IT BACK LOOP(N - 1)

IT'S SHOWTIME
    TALK TO THE HAND COUNT(7)
    TALK TO THE HAND LEFT(8)
    TALK TO THE HAND LOOP(2000000)
    TALK TO THE HAND $fn(2000000)
ARN
    "$1" fmt main.arn --check || exit 2
    "$1" emit-c main.arn >main.c || exit 2
    sed 's/^restart: ;/restart: emergency();/' main.c >safe.c || exit 2
    [ "$(grep -c 'restart: emergency();' safe.c)" = 4 ] || exit 2
    cc -std=c17 -O0 -include probe.h safe.c -o app || exit 2
    status=0
    ./app >out 2>err || status=$?
    printf '7\n8\n42\n' | cmp - out || exit 2
    if [ "$status" = 77 ] && [ ! -s err ]; then
        missing="$missing $fn"
        continue
    fi
    [ "$status" = 1 ] || exit 2
    lines=1
    if [ "$fn" = LEFT ]; then lines='6 11'; fi
    for n in $lines; do
        if printf 'line %s: stack exhausted\n' "$n" | cmp -s - err; then continue 2; fi
    done
    exit 2
done
if [ -n "$missing" ]; then
    echo "RED: recursion reached the emergency stack floor without a diagnostic in$missing"
    exit 1
fi
