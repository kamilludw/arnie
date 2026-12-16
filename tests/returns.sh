#!/bin/sh
set -eu
a="$PWD/build/arnie"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
cat > defs <<'ARN'
WHAT THE HELL ARE YOU Trouble
    Empty

LEARN IT WELL read() (int, Trouble?)
    TAKE IT BACK 42, NO CHANCE

ARN
cat defs > test.arn
cat >> test.arn <<'ARN'
DO IT LEARN IT WELL mark(x: int) int
    TALK TO THE HAND x
    TAKE IT BACK x

DO IT LEARN IT WELL triple() (int,string,int)
    TAKE IT BACK mark(1),"ok",mark(2)

LEARN IT WELL count(n: int) (int, bool)
    WHAT IF THIS IS A DREAM n > 0
        TAKE IT BACK (count(n - 1))
    TAKE IT BACK n, NEGATIVE

LEARN IT WELL forward() Trouble?
    STAY HERE _, err = read()
    TAKE IT BACK err

IT'S SHOWTIME
    STAY HERE _,_,last:int=triple()
    TALK TO THE HAND last
    STAY HERE _, _ = read()
    STAY HERE data, err = read()
    WHAT IF THIS IS A DREAM NO CHANCE == err && data == 42
        TALK TO THE HAND "yes"
    WHAT IF THIS IS A DREAM !(err != NO CHANCE)
        TALK TO THE HAND data
    LIQUID METAL n, _ = count(1000000)
    n += 1
    TALK TO THE HAND n
    TALK TO THE HAND forward() == NO CHANCE
ARN
"$a" fmt test.arn --stdout > canonical.arn
grep -Fq 'STAY HERE _, _, last: int = triple()' canonical.arn
"$a" fmt canonical.arn --check
"$a" emit-c canonical.arn > test.c
grep -Fq 'goto restart;' test.c
"$a" run canonical.arn > actual
printf '1\n2\n2\nyes\n42\n1\nAFFIRMATIVE\n' | cmp - actual
reject() {
    cat defs > bad.arn
    printf "IT'S SHOWTIME\n    %b\n" "$2" >> bad.arn
    if "$a" check bad.arn --json 2>err; then exit 1; fi
    grep -Fq "$1" err || { cat err; exit 1; }
}
reject E020 'STAY HERE value, _ = read()'
reject E010 'STAY HERE value, err = read()\n    TALK TO THE HAND value'
reject E020 'STAY HERE _, err = read()\n    STAY HERE _ = err'
reject E020 'STAY HERE _, err = read()\n    WHAT IF THIS IS A DREAM AFFIRMATIVE\n        WHAT IF THIS IS A DREAM err != NO CHANCE\n            TALK TO THE HAND 1'
reject E010 'STAY HERE value, err = read()\n    WHAT IF THIS IS A DREAM err == NO CHANCE\n        TALK TO THE HAND value\n    TALK TO THE HAND value'
reject E010 'LIQUID METAL value, err = read()\n    WHAT IF THIS IS A DREAM err != NO CHANCE\n        TALK TO THE HAND 1\n    err = NO CHANCE\n    WHAT IF THIS IS A DREAM err == NO CHANCE\n        TALK TO THE HAND value'
reject E021 'STAY HERE _ = read()'
reject E021 'STAY HERE _, _, _ = read()'
reject E010 'STAY HERE value: string, err = read()'
reject E009 'STAY HERE x, x = read()'
reject E007 'STAY HERE _, err = read()\n    WHAT IF THIS IS A DREAM err == NO CHANCE\n        STAY HERE x = 1\n        TALK TO THE HAND x\n    TALK TO THE HAND x'
reject E020 'read()'
for values in '1' '1, NO CHANCE, 3' '"bad", NO CHANCE' '1, 3'; do
    sed "s/42, NO CHANCE/$values/" defs > bad.arn
    printf "IT'S SHOWTIME\n    STAY HERE _, _ = read()\n" >> bad.arn
    if "$a" check bad.arn 2>err; then exit 1; fi
    grep -Fq E022 err
done
reject E020 'REPEAT\n        STAY HERE _, err = read()\n        WHAT IF THIS IS A DREAM AFFIRMATIVE\n            ABORT MISSION\n        WHAT IF THIS IS A DREAM err == NO CHANCE\n            GO ON'
reject 'one target per result' 'STAY HERE _ = read()'
grep -Fq 'Add a name or _ for each result.' err
reject 'one target per result' 'read()'
reject E020 'REPEAT\n        STAY HERE _, err = read()\n        WHAT IF THIS IS A DREAM AFFIRMATIVE\n            GO ON\n        WHAT IF THIS IS A DREAM err == NO CHANCE\n            GO ON'
reject E010 'LIQUID METAL value, err = read()\n    WHAT IF THIS IS A DREAM AFFIRMATIVE\n        WHAT IF THIS IS A DREAM err != NO CHANCE\n            err = NO CHANCE\n    WHAT IF THIS IS A DREAM err == NO CHANCE\n        TALK TO THE HAND value'
sh "$OLDPWD/tests/milestones/0.7.1.sh" "$a"
