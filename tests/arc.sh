#!/bin/sh
set -eu
a=$PWD/build/arnie
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
cd "$d"
cat >arc.arn <<'ARN'
WHAT THE HELL ARE YOU Box
    Full(string)

LEARN IT WELL swap(n: int, x: string, y: string) (string, string)
    WHAT IF THIS IS A DREAM n == 0
        TAKE IT BACK x, y
    TAKE IT BACK swap(n - 1, y, x)

DO IT LEARN IT WELL mark(x: string) string
    TALK TO THE HAND x
    TAKE IT BACK x

IT'S SHOWTIME
    STAY HERE a, _ = swap(100001, string.concat("", "a"), string.concat("b", ""))
    LIQUID METAL opt: Box? = Box.Full(a)
    WHAT IF THIS IS A DREAM opt != NO CHANCE
        HOW DO I LOOK opt
            Full(text)
                opt = NO CHANCE
                TALK TO THE HAND string.concat(mark(text), mark("é"))
    LIQUID METAL i = 0
    REPEAT
        STAY HERE x = string.concat("out", "er")
        i += 1
        WHAT IF THIS IS A DREAM i == 1
            GO ON
        HOW DO I LOOK Box.Full(string.concat("in", "ner"))
            Full(y)
                TALK TO THE HAND x == y || string.concat("", y) == y
                ABORT MISSION
    TALK TO THE HAND a
ARN
"$a" fmt arc.arn
"$a" fmt arc.arn --check
"$a" emit-c arc.arn >arc.c
cat >test.c <<'C'
#include <stdio.h>
#define ARC_FREE(bytes) fprintf(stderr,"%s\n",bytes)
#define main program
#include "arc.c"
#undef main
int main(void) { return program() || arc_live; }
C
cc -std=c17 -fsanitize=address,undefined -fno-sanitize-recover=all test.c -o test
./test >out 2>err
printf 'b\né\nbé\nAFFIRMATIVE\nb\n' | cmp - out
printf 'a\nbé\nouter\ninner\ninner\nouter\nb\n' | cmp - err
for pair in '10|"x", 1' '10|NEGATIVE, ""' '21|"x"' '21|"x", "", ""'; do
    printf "%s\n" "IT'S SHOWTIME" "    STAY HERE _ = string.concat(${pair#*|})" >bad.arn
    if "$a" check bad.arn 2>err; then exit 1; fi
    grep -q "E0${pair%%|*}:" err
    if [ "${pair%%|*}" = 10 ]; then grep -q "E010: expected string" err; fi
done
