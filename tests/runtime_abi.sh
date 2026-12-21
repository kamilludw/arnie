#!/bin/sh
set -eu
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
cc17() {
    cc -std=c17 -target arm64-apple-macos15.0 -fsanitize=address,undefined \
        -fno-sanitize-recover=all "$@"
}
# Exercise the shipping provider independently of the generated declarations.
cat >"$d/probe.c" <<'C'
#include <assert.h>
#include <stdint.h>
uint32_t arnie_runtime_version(void);
int64_t arnie_runtime_next(int64_t);
int32_t arnie_runtime_checked(int32_t, int64_t, int64_t, int64_t *);
int main(void) {
    assert(arnie_runtime_version() == 0x10000);
    assert(arnie_runtime_next(-1) == 0);
    assert(arnie_runtime_next(0) == 1);
    assert(arnie_runtime_next(INT64_MAX-1) == INT64_MAX);
    assert(arnie_runtime_next(INT64_MAX) == 0);
    int64_t out;
    assert(arnie_runtime_checked('+',INT64_MAX,1,&out) == 1);
    assert(arnie_runtime_checked('-',INT64_MIN,1,&out) == 1);
    assert(arnie_runtime_checked('*',INT64_MAX,2,&out) == 1);
    assert(arnie_runtime_checked('/',INT64_MIN,-1,&out) == 1);
    assert(arnie_runtime_checked('%',9,0,&out) == 2);
    assert(!arnie_runtime_checked('/',-9,2,&out) && out == -4);
    assert(!arnie_runtime_checked('%',-9,2,&out) && out == -1);
}
C
cc17 -Wall -Wextra -Werror -c src/runtime.c -o "$d/runtime.o"
cc17 "$d/probe.c" "$d/runtime.o" -o "$d/probe"
"$d/probe"
"$1" emit-c examples/runtime/contract.arn >"$d/main.c"
cc17 -DARNIE_EXTERNAL_RUNTIME "$d/main.c" "$d/runtime.o" -o "$d/app"
"$d/app" >"$d/out"
cmp tests/output/runtime.txt "$d/out"
# Closing the first resource must not recycle its handle.
cat >"$d/handles.arn" <<'ARN'
DO IT LEARN IT WELL OPEN() int
    STAY HERE H, ERR = ioReader("VERSION")
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK -1
    WHAT IF THIS IS A DREAM ioClose(H) != NO CHANCE
        TAKE IT BACK -2
    TAKE IT BACK H

IT'S SHOWTIME
    TALK TO THE HAND OPEN()
    TALK TO THE HAND OPEN()
ARN
"$1" emit-c "$d/handles.arn" >"$d/handles.c"
cc17 -DARNIE_EXTERNAL_RUNTIME "$d/handles.c" "$d/runtime.o" -o "$d/handles"
"$d/handles" >"$d/out"
printf '1\n2\n' | cmp - "$d/out"
# Programs without I/O must negotiate before their first instruction too.
cat >"$d/old.c" <<'C'
#include <stdint.h>
uint32_t arnie_runtime_version(void) { return 0; }
int32_t arnie_runtime_checked(int32_t op, int64_t a, int64_t b, int64_t *out) {
    return 1;
}
C
"$1" emit-c examples/deployment/main.arn >"$d/plain.c"
cc17 -DARNIE_EXTERNAL_RUNTIME "$d/plain.c" "$d/old.c" -o "$d/plain"
status=0
"$d/plain" >"$d/out" 2>"$d/err" || status=$?
[ "$status" = 1 ] && [ ! -s "$d/out" ] || exit 1
grep -F 'need 1.0, found 0.0' "$d/err" >/dev/null
# A single compiler invocation can see the client flag in both units.
cc17 -DARNIE_EXTERNAL_RUNTIME "$d/main.c" src/runtime.c -o "$d/combined"
"$d/combined" >"$d/out"
cmp tests/output/runtime.txt "$d/out"
