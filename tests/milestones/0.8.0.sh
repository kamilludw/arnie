#!/bin/sh
set -u
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cat >"$d/sample.arn" <<'ARN' || exit 2
WHAT'S IN THIS Label
    text: string

LEARN IT WELL makeLabel(prefix: string) Label
    WHAT IF THIS IS A DREAM prefix != ""
        STAY HERE title = string.concat(prefix, "!")
        TAKE IT BACK Label(text = title)
    TAKE IT BACK Label(text = "")

IT'S SHOWTIME
    LIQUID METAL i = 0
    REPEAT i < 1000
        STAY HERE copy = makeLabel("Hi")
        WHAT IF THIS IS A DREAM copy.text != "Hi!"
            TALK TO THE HAND "wrong"
        i += 1
    TALK TO THE HAND makeLabel("Hi").text
ARN
"$1" check "$d/sample.arn" 2>"$d/err"
rc=$?
cat "$d/err" >&2
if [ "$rc" = 1 ] && grep -Fq ':6:33: E004: reserved name' "$d/err"; then
    echo 'RED: string.concat rejected as a reserved name'
    exit 1
fi
[ "$rc" = 0 ] || exit 2
"$1" emit-c "$d/sample.arn" >"$d/sample.c" || exit 2
cat >"$d/test.c" <<'C' || exit 2
#define main sample
#include "sample.c"
#undef main
int main(void) {
    for (int i=0; i<3; i++)
        if (sample() || arc_live || arc_allocations != 1001u*(i+1)) return 1;
}
C
cc -std=c17 -fsanitize=address,undefined -fno-sanitize-recover=all "$d/test.c" -o "$d/test" || exit 2
"$d/test" >"$d/out" || exit 2
printf 'Hi!\nHi!\nHi!\n' | cmp - "$d/out" || exit 2
