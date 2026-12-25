#!/bin/sh
set -eu
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
LEARN IT WELL COUNT(N: int) int
    WHAT IF THIS IS A DREAM N == 0
        TAKE IT BACK 0
    TAKE IT BACK 1 + COUNT(N - 1)

IT'S SHOWTIME
    TALK TO THE HAND COUNT(12000)
    HE HAD TO SPLIT
        STAY HERE X = COUNT(12000)
    TALK TO THE HAND X
ARN
"$1" emit-c main.arn >main.c || exit 2
# Stop before a short stack could overflow. Only a worker can report 77.
cat >probe.h <<'C' || exit 2
#include <pthread.h>
#include <stdint.h>
#include <stdlib.h>
static void probe(void) {
    pthread_t self = pthread_self();
    uintptr_t bottom = (uintptr_t)pthread_get_stackaddr_np(self) - pthread_get_stacksize_np(self);
    if ((uintptr_t)__builtin_frame_address(0) < bottom + 131072)
        exit(pthread_main_np() ? 78 : 77);
}
C
sed '/^static int64_t fn0(int64_t v.*) {$/s/$/ probe();/' main.c >safe.c || exit 2
grep -q ' probe();' safe.c || exit 2
cc -std=c17 -O0 -include probe.h safe.c -o safe || exit 2
status=0
ARNIE_TASK_TRACE=1 ./safe >out 2>err || status=$?
grep -qx 'task start 1 0 call thread' err || exit 2
if [ "$status" = 77 ] && printf '12000\n' | cmp -s - out; then
    echo 'RED: the worker ran low on stack before completing the same 12000 calls as the parent'
    exit 1
fi
[ "$status" = 0 ] || exit 2
printf '12000\n12000\n' | cmp - out || exit 2
