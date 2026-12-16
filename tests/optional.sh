#!/bin/sh
set -eu
a="$PWD/build/arnie"
sh tests/milestones/0.6.0.sh "$a"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
cat > ok.arn <<'ARN'
WHAT THE HELL ARE YOU Signal
    Ready(int)

LEARN IT WELL missing() string?
    TAKE IT BACK NO CHANCE

DO IT LEARN IT WELL nextSignal() Signal?
    TALK TO THE HAND "once"
    TAKE IT BACK Signal.Ready(42)

IT'S SHOWTIME
    STAY HERE s:string ?=""
    WHAT IF THIS IS A DREAM NO CHANCE == s
        TALK TO THE HAND "absent"
    I GUESS NOT
        TALK TO THE HAND s
    STAY HERE b:bool?=NEGATIVE
    WHAT IF THIS IS A DREAM b != NO CHANCE
        TALK TO THE HAND b
    TALK TO THE HAND missing() == NO CHANCE
    STAY HERE signal = nextSignal()
    WHAT IF THIS IS A DREAM signal != NO CHANCE
        HOW DO I LOOK signal
            Ready(value)
                TALK TO THE HAND value
    LIQUID METAL n: int? = NO CHANCE
    n = -9223372036854775808
    WHAT IF THIS IS A DREAM n != NO CHANCE
        TALK TO THE HAND n
ARN
"$a" fmt ok.arn --stdout > canonical.arn
grep -F 's: string? = ""' canonical.arn
"$a" fmt canonical.arn --check
"$a" run canonical.arn > actual
printf '\nNEGATIVE\nAFFIRMATIVE\nonce\n42\n-9223372036854775808\n' | cmp - actual
reject() {
    printf "IT'S SHOWTIME\n    LIQUID METAL n: int? = 1\n%b\n" "$2" > bad.arn
    if "$a" check bad.arn 2>err; then exit 1; fi
    grep -Fq "$1" err || { cat err; exit 1; }
}
reject E010 '    WHAT IF THIS IS A DREAM n != NO CHANCE\n        TALK TO THE HAND n\n    TALK TO THE HAND n'
reject E010 '    WHAT IF THIS IS A DREAM n != NO CHANCE\n        n = NO CHANCE\n        TALK TO THE HAND n'
reject E010 '    WHAT IF THIS IS A DREAM n != NO CHANCE\n        WHAT IF THIS IS A DREAM AFFIRMATIVE\n            n = NO CHANCE\n        TALK TO THE HAND n'
reject E010 '    WHAT IF THIS IS A DREAM n == NO CHANCE\n        TALK TO THE HAND n'
reject E010 '    WHAT IF THIS IS A DREAM n\n        TALK TO THE HAND 1'
reject E010 '    STAY HERE x: bool? = n'
reject E010 '    STAY HERE x = NO CHANCE'
reject E010 '    STAY HERE x = n < NO CHANCE'
reject E017 '    STAY HERE x: int?? = 1'
reject E010 '    WHAT IF THIS IS A DREAM n != NO CHANCE\n        REPEAT\n            TALK TO THE HAND n\n            n = NO CHANCE'
reject E010 '    STAY HERE valid = n != NO CHANCE\n    n = NO CHANCE\n    WHAT IF THIS IS A DREAM valid\n        TALK TO THE HAND n'
