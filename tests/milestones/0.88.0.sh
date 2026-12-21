#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE HANDLE, FAILURE = ioWriter("opened")
    WHAT IF THIS IS A DREAM FAILURE != NO CHANCE
        ioStatus(1)
    I GUESS NOT
        TALK TO THE HAND HANDLE + 41
        WHAT IF THIS IS A DREAM ioClose(HANDLE) != NO CHANCE
            ioStatus(2)
ARN
cat >provider.c <<'C' || exit 2
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
uint32_t arnie_runtime_version(void) { return VERSION; }
int64_t arnie_runtime_next(int64_t previous) {
    if (previous != 0) abort();
    puts("next");
    return 1;
}
int32_t arnie_runtime_checked(int32_t op, int64_t a, int64_t b, int64_t *out) {
    if (op != '+' || a != 1 || b != 41) abort();
    puts("add");
    *out = 42;
    return 0;
}
C
"$1" emit-c main.arn >main.c || exit 2
compile() {
    cc -std=c17 -target arm64-apple-macos15.0 -DARNIE_EXTERNAL_RUNTIME \
        "-DVERSION=$1" main.c provider.c -o app || exit 2
}
compile 0x20000
status=0
./app >out 2>err || status=$?
if [ "$status" = 0 ] && [ -f opened ] && [ ! -s err ] && printf '42\n' | cmp -s - out; then
    echo 'RED: program opened a file and printed 42 despite incompatible runtime ABI 2.0'
    exit 1
fi
[ "$status" = 1 ] && [ ! -e opened ] && [ ! -s out ] || exit 2
printf 'Arnie runtime ABI mismatch: need 1.0, found 2.0. Relink with a compatible runtime.\n' | cmp - err || exit 2
for version in 0x10000 0x1ffff; do
    compile "$version"
    ./app >out 2>err && [ -f opened ] && [ ! -s err ] || exit 2
    printf 'next\nadd\n42\n' | cmp - out || exit 2
    rm opened || exit 2
done
