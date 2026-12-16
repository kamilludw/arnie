#!/bin/sh
set -eu
a=$PWD/build/arnie
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
reject() {
    printf "WHAT THE HELL ARE YOU A\n    X\n    Y(int, bool)\nWHAT THE HELL ARE YOU B\n    Z\nLEARN IT WELL f(n: int) int\n    HOW DO I LOOK %s\n%b\nIT'S SHOWTIME\n    TALK TO THE HAND f(1)\n" "${3:-A.X}" "$2" > bad.arn
    if "$a" check bad.arn 2>err; then exit 1; fi
    grep -Fq "$1" err || { cat err; exit 1; }
}
x='        X\n            TAKE IT BACK n'
y='        Y(_, _)\n            TAKE IT BACK n'
reject 'missing match arm' "$x"
reject 'duplicate match arm' "$x\n$x"
reject 'unknown variant' "$x\n        Z"
reject 'expected an enum' "$x" n
reject 'expected an indented' "$x\n        Y(_, _)"
reject 'unit variant' '        X()'
for pattern in Y 'Y()' 'Y(a)' 'Y(_, _, _)'; do
    reject 'wrong binding count' "        $pattern"
done
reject 'duplicate or shadowed name' '        Y(n, _)'
reject 'duplicate or shadowed name' '        Y(a, a)'
reject 'payload type mismatch' '        Y(a: bool, _)'
reject 'immutable binding' '        Y(a, _)\n            a = 1'
reject 'unused local' '        Y(a, _)\n            TAKE IT BACK n'
reject 'unknown' '        Y(a, _)\n            TAKE IT BACK a\n        X\n            TAKE IT BACK a'
reject 'function can reach' "$x\n        Y(_, _)\n            STAY HERE _ = n"
reject 'unreachable statement' "$x\n$y\n    TAKE IT BACK n"
reject 'requires REPEAT' "$x\n        Y(_, _)\n            GO ON"
cat > loop.arn <<'ARN'
WHAT THE HELL ARE YOU Step
    Next(int)
    Done(string)

DO IT LEARN IT WELL step(n: int) Step
    TALK TO THE HAND n
    WHAT IF THIS IS A DREAM n == 0
        TAKE IT BACK Step.Next(1)
    TAKE IT BACK Step.Done("done")

IT'S SHOWTIME
    LIQUID METAL n = 0
    REPEAT
        HOW DO I LOOK step(n)
            Done(value)
                TALK TO THE HAND value
                ABORT MISSION
            Next(value)
                HOW DO I LOOK Step.Next(value)
                    Next(x)
                        n = x
                        GO ON
                    Done(_)
                        ABORT MISSION
    TALK TO THE HAND "end"
ARN
sed 's/Next(value)$/Next ( value )/;s/HOW DO/HOW   DO/g' loop.arn | "$a" fmt - --stdout > formatted.arn
cmp loop.arn formatted.arn
"$a" fmt formatted.arn --check
"$a" emit-c formatted.arn > loop.c
cc -std=c17 loop.c -o loop
./loop > actual
printf '0\n1\ndone\nend\n' | cmp - actual

cat > resume.arn <<'ARN'
WHAT THE HELL ARE YOU State
    Waiting
    Ready(bool)
    Done

IT'S SHOWTIME
    LIQUID METAL state = State.Waiting
    HOW DO I LOOK state
        Waiting
            state = State.Ready(AFFIRMATIVE)
        Ready(flag)
            TALK TO THE HAND flag
        Done
            TALK TO THE HAND "unexpected"
    HOW DO I LOOK state
        Waiting
            TALK TO THE HAND "unexpected"
        Ready(flag)
            TALK TO THE HAND flag
            state = State.Done
        Done
            TALK TO THE HAND "unexpected"
    TALK TO THE HAND state == State.Done
ARN
"$a" run resume.arn > actual
printf 'AFFIRMATIVE\nAFFIRMATIVE\n' | cmp - actual
